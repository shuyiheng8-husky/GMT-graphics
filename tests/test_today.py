# -*- coding: utf-8 -*-
"""今天这三件事：测线采样、科研制图、脚本与中文工程。对照的是命令、数字和图，不是退出码本身。"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import server
import gmt_modules_ext

OUT = ROOT / "交付"
GRID = ROOT / "sample" / "sample_grid_wpac.grd"
WIDE = ROOT / "sample" / "wpac_120_160_10m.grd"
XYZ = ROOT / "sample" / "sample_xyz_wpac.txt"


def ctx():
    return {
        "GMT": server.GMT, "gmt_env": server.gmt_env, "ROOT": server.ROOT,
        "OUTPUT": server.OUTPUT, "UPLOADS": server.UPLOADS, "WORK": server.WORK,
        "Log": server.Log, "run_gmt": server.run_gmt, "catalog": server.MODULE_CATALOG,
        "PIPELINE": server.PIPELINE,
    }


def gmt(*args, cwd=None):
    proc = subprocess.run(
        [server.GMT, *args], cwd=cwd or ROOT, env=server.gmt_env(),
        capture_output=True,
    )
    text = (proc.stdout or b"").decode("utf-8", "replace")
    err = (proc.stderr or b"").decode("utf-8", "replace")
    return proc.returncode, text, err


def rows_of(text: str) -> list[list[float]]:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(">") or line.startswith("#"):
            continue
        out.append([float(part) for part in line.split()])
    return out


def test_grdtrack_keeps_the_selected_grid():
    cat = server.MODULE_CATALOG
    mod = gmt_modules_ext.module_by_name(cat, "grdtrack")
    table = str(ROOT / "sample" / "sample_xyz_wpac.txt")
    fields = {
        "table_path": table, "src_table": "file",
        "infile_path": str(GRID), "src_grid": "file",
    }
    args, _ = gmt_modules_ext.build_module_command(
        mod, gmt_modules_ext._assemble_friendly("grdtrack", fields), {}, ROOT, "t",
    )
    assert args[0] == table
    assert f"-G{GRID}" in args, args
    linked = [
        {"from": "a", "to": "t", "from_port": "grid", "to_port": "grid", "kind": "data"},
        {"from": "b", "to": "t", "from_port": "grid", "to_port": "grid", "kind": "data"},
    ]
    products = {"a": {"grid": str(GRID)}, "b": {"grid": str(WIDE)}}
    nodes = {"a": {"module": "grdcut"}, "b": {"module": "grdcut"}}
    via_link = gmt_modules_ext._apply_ports(
        mod, {"src_grid": "link", "infile_path": str(WIDE), "table_path": table},
        linked, products, nodes,
    )
    assert via_link["_grids"] == [str(GRID), str(WIDE)]
    args_link, _ = gmt_modules_ext.build_module_command(mod, via_link, {}, ROOT, "t")
    gpos = [a for a in args_link if a.startswith("-G")]
    assert gpos == [f"-G{GRID}", f"-G{WIDE}"], gpos
    back = dict(via_link)
    back["src_grid"] = "file"
    back["infile_path"] = str(GRID)
    chosen = gmt_modules_ext._apply_ports(mod, back, linked, products, nodes)
    assert chosen["_grids"] == [str(GRID)]


def test_project_modes():
    mod = gmt_modules_ext.module_by_name(server.MODULE_CATALOG, "project")

    def build(fields):
        return gmt_modules_ext.build_module_command(mod, fields, {}, ROOT, "t")[0]

    ends = build({
        "opt_C": "150/20", "opt_C_on": "1", "opt_E": "160/25", "opt_E_on": "1",
        "opt_G": "10k", "opt_G_on": "1", "opt_Q_on": "1",
    })
    assert "-C150/20" in ends and "-E160/25" in ends and "-G10k" in ends
    assert not any(not a.startswith("-") for a in ends)
    az = build({
        "opt_C": "150/20", "opt_C_on": "1", "opt_A": "45", "opt_A_on": "1",
        "opt_L": "0/100", "opt_L_on": "1", "opt_G": "10k", "opt_G_on": "1", "opt_Q_on": "1",
    })
    assert "-A45" in az and "-L0/100" in az
    closed = {
        "opt_C": "150/20", "opt_C_on": "0", "opt_E": "160/25", "opt_E_on": "1",
        "opt_G": "10k", "opt_G_on": "1",
    }
    try:
        build(closed)
    except RuntimeError as exc:
        assert "端点模式" in str(exc) and "方位模式" in str(exc)
    else:
        raise AssertionError("关掉的 -C 仍被当成端点模式")
    table = build({
        "table_path": str(XYZ), "opt_C": "150/20", "opt_C_on": "1",
        "opt_A": "45", "opt_A_on": "1", "opt_Q_on": "1",
    })
    assert table[0] == str(XYZ)


def test_title_is_not_treated_as_a_file():
    args, _work, info = gmt_modules_ext.stage_call(
        ["grdimage", str(GRID), "-Baf+t西太平洋地形", "-Cgeo"],
        ROOT / "work",
    )
    assert "-Baf+t西太平洋地形" in args, args
    assert not any("out" in a and a.startswith("-B") for a in args)
    assert info == {} or "-Baf+t西太平洋地形" in args


def test_cpt_pick_replaces_stale_value():
    fields = {"cpt_name": "turbo", "opt_C": "geo", "opt_C_on": "1", "cpt_range": "-8000/0"}
    got = gmt_modules_ext._assemble_friendly("makecpt", fields)
    assert got["opt_C"] == "turbo"
    args, _ = gmt_modules_ext.build_module_command(
        gmt_modules_ext.module_by_name(server.MODULE_CATALOG, "makecpt"), got, {}, ROOT, "t",
    )
    assert "-Cturbo" in args and "-Cgeo" not in args


def _track_spec(grid_mode: str):
    grid = str(GRID)
    return {
        "name": "测线采样", "dpi": 120,
        "nodes": [
            {"id": "p", "module": "project", "x": 40, "y": 80, "fields": {
                "opt_C": "150/20", "opt_C_on": "1", "opt_E": "160/25", "opt_E_on": "1",
                "opt_G": "10k", "opt_G_on": "1", "opt_Q_on": "1",
            }},
            {"id": "t", "module": "grdtrack", "x": 360, "y": 80, "fields": {
                "src_table": "link", "src_grid": grid_mode, "infile_path": grid,
            }},
        ],
        "edges": [
            {"from": "p", "to": "t", "from_port": "table", "to_port": "table", "kind": "data"},
        ],
    }


def test_track_matches_native_gmt():
    folder = OUT / "测线"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    code, native_track, err = gmt("project", "-C150/20", "-E160/25", "-G10k", "-Q")
    assert code == 0, err
    native_rows = rows_of(native_track)
    assert len(native_rows) >= 2
    assert abs(native_rows[0][0] - 150) < 0.05 and abs(native_rows[0][1] - 20) < 0.05
    (folder / "原生测线.txt").write_text(native_track, encoding="utf-8")
    spec = _track_spec("file")
    (folder / "工程.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    res = gmt_modules_ext.run_workflow(ctx(), spec)
    (folder / "日志.txt").write_text(res.get("log") or "", encoding="utf-8")
    assert res.get("ok"), res.get("error")
    assert "-G" in (res.get("node_detail") or {}).get("t", {}).get("argv", "")
    produced = Path(res["products"]["t"])
    app_rows = rows_of(produced.read_text(encoding="utf-8", errors="replace"))
    shutil.copy2(produced, folder / "采样表.txt")
    assert len(app_rows) == len(native_rows)
    native_pts = folder / "原生测线.txt"
    code_z, ztext, zerr = gmt("grdtrack", str(native_pts), "-G" + str(GRID))
    assert code_z == 0, zerr
    native_z = rows_of(ztext)
    assert len(app_rows) == len(native_z)
    for got, exp in zip(app_rows, native_z):
        assert abs(got[0] - exp[0]) < 1e-4 and abs(got[1] - exp[1]) < 1e-4
        assert abs(got[-1] - exp[-1]) < 1.0
    points = "145 15\n155 22\n160 12\n"
    pts = folder / "控制点.txt"
    pts.write_text(points, encoding="utf-8")
    code, text, err = gmt("grdtrack", str(pts), "-G" + str(GRID))
    assert code == 0, err
    control = rows_of(text)
    expect = [-2770, -5541, -5108]
    for row, z in zip(control, expect):
        assert abs(row[-1] - z) < 1.0, (row, z)
    (folder / "控制点采样.txt").write_text(text, encoding="utf-8")
    missing = _track_spec("file")
    missing["nodes"][1]["fields"]["infile_path"] = str(ROOT / "sample" / "没有这张网格.grd")
    bad = gmt_modules_ext.run_workflow(ctx(), missing)
    assert not bad.get("ok")
    assert bad.get("node_status", {}).get("t") == "error"
    assert "grdtrack" in ((bad.get("error") or "") + (bad.get("log") or ""))
    assert "没有这张网格" in ((bad.get("error") or "") + (bad.get("log") or ""))
    (folder / "缺网格日志.txt").write_text(bad.get("log") or "", encoding="utf-8")
    code_az, az_text, az_err = gmt("project", "-C150/20", "-A45", "-L0/100", "-G10k", "-Q")
    assert code_az == 0, az_err
    (folder / "方位测线.txt").write_text(az_text, encoding="utf-8")
    summary = {
        "测线行数": len(native_rows),
        "起点": native_rows[0][:2],
        "终点": native_rows[-1][:2],
        "控制点": expect,
        "采样命令": (res.get("node_detail") or {}).get("t", {}).get("argv"),
    }
    (folder / "对照.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


def _region():
    return {"region_w": "148", "region_e": "162", "region_s": "14", "region_n": "26"}


def _science_spec(cpt: str, dpi: int, preview: bool):
    region = _region()
    return {
        "name": "西太平洋局部", "dpi": dpi, "preview": preview,
        "nodes": [
            {"id": "b", "module": "blockmedian", "x": 40, "y": 40, "fields": {
                "table_path": str(XYZ), "src_table": "file", "opt_I": "10m", "opt_I_on": "1", **region,
            }},
            {"id": "s", "module": "surface", "x": 40, "y": 220, "fields": {
                "src_table": "link", "opt_I": "10m", "opt_I_on": "1", **region,
            }},
            {"id": "m", "module": "makecpt", "x": 40, "y": 400, "fields": {
                "cpt_name": cpt, "opt_C": cpt, "opt_C_on": "1", "cpt_range": "-8000/0",
            }},
            {"id": "i", "module": "grdimage", "x": 340, "y": 80, "fields": {
                "src_grid": "link", "src_cpt": "link", "hillshade": "0", "show_frame": "1",
                "proj_code": "M", "width_cm": "12", "width_unit": "c", "cpt_name": cpt, **region,
            }},
            {"id": "c", "module": "grdcontour", "x": 340, "y": 280, "fields": {
                "src_grid": "link", "show_frame": "0", "opt_C": "1000", "opt_C_on": "1",
                "opt_W": "0.6p,20/20/20", "opt_W_on": "1",
                "proj_code": "M", "width_cm": "12", "width_unit": "c", **region,
            }},
            {"id": "k", "module": "coast", "x": 620, "y": 80, "fields": {"pen_w": "0.4"}},
            {"id": "bar", "module": "colorbar", "x": 620, "y": 260, "fields": {
                "src_cpt": "link", "bar_pos": "bottom", "show_frame": "1", "width_cm": "12",
            }},
        ],
        "edges": [
            {"from": "b", "to": "s", "from_port": "table", "to_port": "table", "kind": "data"},
            {"from": "s", "to": "i", "from_port": "grid", "to_port": "grid", "kind": "data"},
            {"from": "s", "to": "c", "from_port": "grid", "to_port": "grid", "kind": "data"},
            {"from": "m", "to": "i", "from_port": "cpt", "to_port": "cpt", "kind": "data"},
            {"from": "m", "to": "bar", "from_port": "cpt", "to_port": "cpt", "kind": "data"},
            {"from": "i", "to": "c", "from_port": "layer", "to_port": "layer", "kind": "layer"},
            {"from": "c", "to": "k", "from_port": "layer", "to_port": "layer", "kind": "layer"},
            {"from": "k", "to": "bar", "from_port": "layer", "to_port": "layer", "kind": "layer"},
        ],
    }


def _png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    assert data[1:4] == b"PNG"
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def _inside_color(path: Path) -> tuple[int, int, int]:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt5.QtGui import QImage
    from PyQt5.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    img = QImage(str(path))
    # 避开外框和色标，取图心附近
    c = img.pixelColor(img.width() // 2, img.height() // 3)
    return c.red(), c.green(), c.blue()


def test_science_preview_and_script():
    folder = OUT / "科研图"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    geo = _science_spec("geo", 120, True)
    turbo = _science_spec("turbo", 120, True)
    formal = _science_spec("turbo", 300, False)
    (folder / "工程_geo预览.json").write_text(json.dumps(geo, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "工程_正式.json").write_text(json.dumps(formal, ensure_ascii=False, indent=2), encoding="utf-8")
    g = gmt_modules_ext.run_workflow(ctx(), geo)
    t = gmt_modules_ext.run_workflow(ctx(), turbo)
    f = gmt_modules_ext.run_workflow(ctx(), formal)
    for name, res in (("geo", g), ("turbo", t), ("formal", f)):
        (folder / f"日志_{name}.txt").write_text(res.get("log") or "", encoding="utf-8")
        assert res.get("ok"), (name, res.get("error"))
    assert g["figures"][0]["preview_only"] and g["figures"][0]["dpi"] == 120
    assert t["figures"][0]["preview_only"] and t["figures"][0]["dpi"] == 120
    assert not f["figures"][0]["preview_only"] and f["figures"][0]["dpi"] == 300
    geo_png = Path(g["paths"]["png"])
    turbo_png = Path(t["paths"]["png"])
    formal_png = Path(f["paths"]["png"])
    formal_pdf = Path(f["paths"]["pdf"])
    shutil.copy2(geo_png, folder / "预览_geo_120.png")
    shutil.copy2(turbo_png, folder / "预览_turbo_120.png")
    shutil.copy2(formal_png, folder / "正式_turbo_300.png")
    shutil.copy2(formal_pdf, folder / "正式_turbo_300.pdf")
    assert _inside_color(geo_png) != _inside_color(turbo_png)
    gw, tw, fw = _png_size(geo_png), _png_size(turbo_png), _png_size(formal_png)
    assert abs(gw[0] - tw[0]) <= 2
    assert fw[0] / gw[0] > 2.2
    assert formal_pdf.read_bytes().startswith(b"%PDF-")
    script = gmt_modules_ext.workflow_script(ctx(), formal)
    (folder / "流程.sh").write_text(script, encoding="utf-8", newline="\n")
    assert "gmt blockmedian" in script and "gmt surface" in script and "gmt grdimage" in script
    assert "gmt grdcontour" in script and "-C1000" in script and "gmt coast" in script and "gmt colorbar" in script
    assert "-Cturbo" in script and "-Cgeo" not in script
    fresh = folder / "脚本复跑"
    fresh.mkdir()
    (fresh / "flow.sh").write_text(script, encoding="utf-8", newline="\n")
    proc = subprocess.run(
        [_bash(), "flow.sh"], cwd=fresh, env=_gmt_bash_env(),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    (folder / "脚本日志.txt").write_text((proc.stdout or "") + "\n" + (proc.stderr or ""), encoding="utf-8")
    assert proc.returncode == 0, proc.stderr[-1500:]
    made = list(fresh.glob("*.png"))
    assert made, "脚本没有写出 png"
    assert abs(_png_size(made[0])[0] - fw[0]) <= 2
    native = _native_science(folder)
    import numpy as np

    def grid(path):
        code, head, err = gmt("grdinfo", "-Cn", str(path))
        assert code == 0, err
        code, text, err = gmt("grd2xyz", str(path), "-Z")
        assert code == 0, err
        values = np.array([float(v) for v in text.split()])
        header = np.array([float(v) for v in head.split()])
        assert int(header[8] * header[9]) == values.size == 6205
        return header, values

    ref, expected = grid(ROOT / "work" / "native_science" / "surf.nc")
    for path in (Path(f["products"]["s"]), fresh / "job" / "s.nc"):
        header, actual = grid(path)
        np.testing.assert_array_equal(ref, header)
        np.testing.assert_array_equal(np.isnan(expected), np.isnan(actual))
        np.testing.assert_allclose(expected, actual, atol=1e-3, rtol=0, equal_nan=True)
    native["finite_values"] = int(np.isfinite(expected).sum())
    native["max_diff_m"] = float(np.nanmax(np.abs(expected - actual)))
    (folder / "原生对照.json").write_text(json.dumps(native, ensure_ascii=False, indent=2), encoding="utf-8")


def _native_science(folder: Path) -> dict:
    work = ROOT / "work" / "native_science"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    code, text, err = gmt(
        "blockmedian", str(XYZ), "-R148/162/14/26", "-I10m", cwd=work,
    )
    assert code == 0, err
    (work / "blocks.txt").write_text(text, encoding="utf-8")
    code, _text, err = gmt(
        "surface", str(work / "blocks.txt"), "-R148/162/14/26", "-I10m", "-G" + str(work / "surf.nc"),
    )
    assert code == 0, err
    code, info, err = gmt("grdinfo", str(work / "surf.nc"))
    assert code == 0, err
    (work / "grdinfo.txt").write_text(info, encoding="utf-8")
    return {"block_rows": len(rows_of(text)), "grdinfo": info.strip().splitlines()[:8]}


def test_chinese_project_keeps_title_and_grid():
    folder = OUT / "中文 目录"
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    grid = folder / "地形网格.grd"
    cpt = folder / "自定义色标.cpt"
    shutil.copy2(GRID, grid)
    cpt.write_text("0 1/0/0 1 255/255/255\n", encoding="utf-8")
    spec = {
        "name": "西太平洋地形", "dpi": 120, "preview": True,
        "nodes": [
            {"id": "i", "module": "grdimage", "fields": {
                "infile_path": str(grid), "src_grid": "file", "hillshade": "0", "show_frame": "1",
                "opt_B": "af+t西太平洋地形", "opt_B_on": "1",
                "proj_code": "M", "width_cm": "10", "width_unit": "c",
                "cpt_name": "geo", "opt_C": str(cpt), "opt_C_on": "1", "src_cpt": "file",
                "region_w": "148", "region_e": "162", "region_s": "14", "region_n": "26",
            }},
        ],
        "edges": [],
    }
    (folder / "工程.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    res = gmt_modules_ext.run_workflow(ctx(), spec)
    (folder / "日志.txt").write_text(res.get("log") or "", encoding="utf-8")
    assert res.get("ok"), res.get("error")
    assert "西太平洋地形" in (res.get("node_detail") or {}).get("i", {}).get("argv", "")
    assert "out1.dat" not in (res.get("node_detail") or {}).get("i", {}).get("argv", "")
    png = Path(res["paths"]["png"])
    shutil.copy2(png, folder / "结果.png")
    shutil.copy2(Path(res["paths"]["pdf"]), folder / "结果.pdf")
    assert png.stat().st_size > 1000
    pdf_text = subprocess.run(["pdftotext", "-enc", "UTF-8", str(folder / "结果.pdf"), "-"],
                              check=True, capture_output=True).stdout.decode("utf-8")
    assert "西太平洋地形" in "".join(pdf_text.split()), pdf_text[:150]
    script = gmt_modules_ext.workflow_script(ctx(), spec)
    (folder / "流程.sh").write_text(script, encoding="utf-8", newline="\n")
    assert "西太平洋地形" in script
    assert "out1.dat" not in script
    fresh = folder / "脚本复跑"
    fresh.mkdir()
    (fresh / "flow.sh").write_text(script, encoding="utf-8", newline="\n")
    env = os.environ.copy()
    env["PATH"] = str(ROOT / "gmt" / "bin") + os.pathsep + env.get("PATH", "")
    proc = subprocess.run(
        [_bash(), "flow.sh"], cwd=fresh, env=_gmt_bash_env(),
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    (folder / "脚本日志.txt").write_text((proc.stdout or "") + "\n" + (proc.stderr or ""), encoding="utf-8")
    assert proc.returncode == 0, proc.stderr[-1500:]


def _gmt_bash_env() -> dict:
    env = server.gmt_env()
    env["PATH"] = str(ROOT / "gmt" / "bin") + os.pathsep + env.get("PATH", "")
    return env


def _bash() -> str:
    for cand in (r"D:\Git\bin\bash.exe", r"C:\Program Files\Git\bin\bash.exe", "bash"):
        try:
            proc = subprocess.run([cand, "--version"], capture_output=True, text=True)
        except OSError:
            continue
        if proc.returncode == 0:
            return cand
    raise AssertionError("没有 bash")


if __name__ == "__main__":
    test_grdtrack_keeps_the_selected_grid()
    test_project_modes()
    test_title_is_not_treated_as_a_file()
    test_cpt_pick_replaces_stale_value()
    test_track_matches_native_gmt()
    test_science_preview_and_script()
    test_chinese_project_keeps_title_and_grid()
    print("today ok")
