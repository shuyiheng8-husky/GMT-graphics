# -*- coding: utf-8 -*-
"""工作流端口、裁剪网格和导出原件。需要捆绑的 GMT。"""
import hashlib
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import gmt_modules_ext
import server


def ctx():
    return {
        "GMT": server.GMT, "gmt_env": server.gmt_env, "ROOT": server.ROOT,
        "OUTPUT": server.OUTPUT, "UPLOADS": server.UPLOADS, "WORK": server.WORK,
        "Log": server.Log, "run_gmt": server.run_gmt, "catalog": server.MODULE_CATALOG,
        "PIPELINE": server.PIPELINE,
    }


def test_names_cover_search_words():
    from desktop_app import CN, KEYS
    assert CN["grdcut"] == "网格裁剪"
    assert "裁剪" in KEYS["grdcut"]
    assert CN["grdtrack"] == "沿迹采样"
    assert "磁性时" in KEYS["mlconverter"]


def test_zero_coordinate_and_old_edge():
    snap = {
        "name": "旧",
        "nodes": [
            {"id": "a", "module": "grdcut", "x": 0, "y": 0, "fields": {}},
            {"id": "b", "module": "grdimage", "x": 10, "y": 0, "fields": {}},
            {"id": "c", "module": "not_a_real_module", "x": 3, "y": 4, "fields": {"opt_R": "1/2/3/4"}},
        ],
        "edges": [
            {"from": "a", "to": "b"},
            {"id": "keep", "from": "b", "to": "c"},
        ],
    }
    out, warnings = gmt_modules_ext.migrate_workflow(snap, server.MODULE_CATALOG, ROOT)
    by = {n["id"]: n for n in out["nodes"]}
    assert by["a"]["x"] == 0 and by["a"]["y"] == 0
    assert by["c"]["module"] == "not_a_real_module"
    assert by["c"]["fields"]["opt_R"] == "1/2/3/4"
    edge = next(e for e in out["edges"] if e["from"] == "a")
    assert edge["from_port"] == "grid" and edge["to_port"] == "grid"
    assert edge["id"]
    assert any("not_a_real_module" in w for w in warnings)


def test_off_switch_wins_and_makecpt_needs_no_table():
    grdcut = gmt_modules_ext.module_by_name(server.MODULE_CATALOG, "grdcut")
    args, _ = gmt_modules_ext.build_module_command(
        grdcut,
        {"infile_path": str(ROOT / "sample" / "sample_grid_wpac.grd"), "opt_R_on": "0", "opt_R": "1/2/3/4"},
        {}, server.UPLOADS, "t",
    )
    assert not any(str(a).startswith("-R") for a in args)
    makecpt = gmt_modules_ext.module_by_name(server.MODULE_CATALOG, "makecpt")
    args, _ = gmt_modules_ext.build_module_command(
        makecpt, {"opt_C_on": "1", "opt_C": "geo", "opt_T_on": "1", "opt_T": "-1000/1000"},
        {}, server.UPLOADS, "t",
    )
    assert "-Cgeo" in args and "-T-1000/1000" in args


def _cut(dpi):
    grid = str(ROOT / "sample" / "sample_grid_wpac.grd")
    spec = {
        "name": f"cut{dpi}", "dpi": dpi,
        "nodes": [
            {"id": "a", "module": "grdcut", "fields": {
                "infile_path": grid, "region_w": "148", "region_e": "162", "region_s": "14", "region_n": "26",
            }},
            {"id": "b", "module": "grdimage", "fields": {
                "src_grid": "link", "proj_code": "M", "width_cm": "12", "cpt_name": "geo", "show_frame": "1", "hillshade": "0",
                "region_w": "148", "region_e": "162", "region_s": "14", "region_n": "26",
            }},
            {"id": "c", "module": "coast", "fields": {"pen_w": "0.55"}},
            {"id": "d", "module": "colorbar", "fields": {"bar_pos": "right"}},
        ],
        "edges": [
            {"from": "a", "to": "b", "from_port": "grid", "to_port": "grid", "kind": "data"},
            {"from": "b", "to": "c", "from_port": "layer", "to_port": "layer", "kind": "layer"},
            {"from": "c", "to": "d", "from_port": "layer", "to_port": "layer", "kind": "layer"},
        ],
    }
    res = gmt_modules_ext.run_workflow(ctx(), spec)
    assert res["ok"], res.get("error")
    return res


def test_cut_grid_and_dpi_and_export():
    res150 = _cut(150)
    prod = next(iter(res150["products"].values()))
    info = subprocess.run([server.GMT, "grdinfo", prod, "-C"], capture_output=True, text=True, env=server.gmt_env())
    nums = []
    for part in info.stdout.split():
        try:
            nums.append(float(part))
        except ValueError:
            pass
    # xmin xmax ymin ymax zmin zmax dx dy nx ny
    assert nums[8] == 85 and nums[9] == 73
    assert abs(nums[4] - (-7558)) < 1 and abs(nums[5] - (-1363)) < 1
    png150 = Image.open(res150["paths"]["png"])
    res300 = _cut(300)
    png300 = Image.open(res300["paths"]["png"])
    ratio = png300.size[0] / png150.size[0]
    assert 1.9 < ratio < 2.1, (png150.size, png300.size)
    pdf = Path(res150["paths"]["pdf"])
    saved = pdf.with_name("export-check.pdf")
    gmt_modules_ext.atomic_replace_copy(pdf, saved)
    assert hashlib.sha256(saved.read_bytes()).digest() == hashlib.sha256(pdf.read_bytes()).digest()
    subprocess.run(["pdftoppm", "-singlefile", "-scale-to", "400", "-png", str(saved),
                    str(saved.with_suffix(""))], check=True, timeout=30)
    with Image.open(saved.with_suffix(".png")) as preview:
        assert preview.convert("L").getextrema()[1] - preview.convert("L").getextrema()[0] > 100
    dest = ROOT / "output" / "图件测试" / "裁剪.png"
    if dest.exists():
        dest.unlink()
    gmt_modules_ext.atomic_replace_copy(Path(res150["paths"]["png"]), dest)
    h1 = hashlib.sha256(Path(res150["paths"]["png"]).read_bytes()).hexdigest()
    h2 = hashlib.sha256(dest.read_bytes()).hexdigest()
    assert h1 == h2
    # 旧图不被后一次同名任务替换
    assert Path(res150["paths"]["png"]).read_bytes() != Path(res300["paths"]["png"]).read_bytes()


def test_sample_points():
    grid = ROOT / "sample" / "sample_grid_wpac.grd"
    pts = ROOT / "work" / "probe_pts.txt"
    pts.parent.mkdir(parents=True, exist_ok=True)
    pts.write_text("145 15\n155 22\n160 12\n", encoding="utf-8")
    p = subprocess.run(
        [server.GMT, "grdtrack", str(pts), f"-G{grid}"],
        capture_output=True, text=True, env=server.gmt_env(),
    )
    assert p.returncode == 0, p.stderr
    vals = [float(line.split()[-1]) for line in p.stdout.splitlines() if line.strip()]
    expect = [-2770, -5541, -5108]
    assert len(vals) == 3
    for got, want in zip(vals, expect):
        assert abs(got - want) < 1, (got, want)


def _role(name, flag):
    import gmt_semantics
    for row in gmt_semantics.views(name):
        if row["flag"] == flag:
            return row["role"]
    return None


def test_option_roles_follow_each_module():
    import gmt_semantics
    names = [m["name"] for m in server.MODULE_CATALOG["modules"]]
    assert len(names) == 158
    for name in names:
        for row in gmt_semantics.views(name):
            if row["role"] == "cpt":
                assert name in gmt_semantics.CPT_CARD
            assert row["zh"]
    assert _role("grdimage", "C") == "cpt"
    assert _role("makecpt", "C") == "cpt"
    assert _role("coast", "C") == "fill"
    assert _role("project", "C") == "center"
    assert _role("surface", "C") == "number"
    assert _role("grdcontour", "C") == "contour"
    assert _role("gmtmath", "C") == "columns"
    assert _role("sample1d", "C") == "cpt_common"
    assert _role("grdcut", "J") == "oblique"
    assert gmt_semantics.binds_projection("surface") is False
    assert gmt_semantics.binds_cpt("project") is False
    leaked = gmt_modules_ext._assemble_friendly("project", {
        "cpt_name": "geo", "proj_code": "M", "width_cm": "12", "width_unit": "c",
    })
    assert not leaked.get("opt_C")
    assert not leaked.get("opt_J")
    image = gmt_modules_ext._assemble_friendly("grdimage", {
        "cpt_name": "geo", "proj_code": "M", "width_cm": "12", "width_unit": "c",
    })
    assert image.get("opt_C") == "geo"
    assert image.get("opt_J") == "M12c"


def test_cpt_bars_use_real_files():
    import cpt_colors
    cpt_colors.load_library(ROOT)
    geo = cpt_colors.find(ROOT, "geo")
    turbo = cpt_colors.find(ROOT, "turbo")
    assert geo["stops"] >= 10
    assert turbo["stops"] >= 100
    assert geo["samples"][0] == (0, 0, 0)
    assert geo["samples"] != turbo["samples"]
    assert geo["samples"][0] != (8, 48, 107)
    src = ROOT / "work" / "redblue.cpt"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text("0\t255/0/0\t1\t0/0/255\n", encoding="utf-8")
    item = cpt_colors.import_cpt(src, ROOT, replace=True)
    assert item["samples"][0][0] > 200 and item["samples"][0][1] < 30
    assert item["samples"][-1][2] > 200 and item["samples"][-1][0] < 30


def test_script_matches_module_meaning():
    grid = str(ROOT / "sample" / "sample_grid_wpac.grd")
    spec = {
        "name": "裁剪后成像", "dpi": 120,
        "nodes": [
            {"id": "a", "module": "grdcut", "fields": {
                "infile_path": grid, "region_w": "148", "region_e": "162", "region_s": "14", "region_n": "26",
            }},
            {"id": "b", "module": "grdimage", "fields": {
                "src_grid": "link", "cpt_name": "geo", "proj_code": "M", "width_cm": "12", "width_unit": "c", "show_frame": "1",
            }},
        ],
        "edges": [{"from": "a", "to": "b", "from_port": "grid", "to_port": "grid", "kind": "data"}],
    }
    text = gmt_modules_ext.workflow_script(ctx(), spec)
    cut = next(line for line in text.splitlines() if "grdcut" in line and not line.strip().startswith("#"))
    assert "-R148/162/14/26" in cut
    assert "-C" not in cut
    assert "gmt begin" in text and "gmt end" in text
    assert "-Cgeo" in text
    assert "mkdir -p" in text
    broken = {
        "name": "缺表", "dpi": 120,
        "nodes": [{"id": "p", "module": "project", "fields": {"cpt_name": "geo", "proj_code": "M", "width_cm": "12"}}],
        "edges": [],
    }
    bad = gmt_modules_ext.workflow_script(ctx(), broken)
    assert "exit 1" in bad
    assert "project" in bad
    assert "gmt project" not in bad
    assert not any("还不能生成命令" in line and "assert True" in line for line in bad.splitlines())


def test_port_snap_and_even_zoom():
    from PyQt5.QtCore import Qt, QPoint, QPointF
    from PyQt5.QtGui import QWheelEvent
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from desktop_app import FigureView, nearest_port
    ports = [
        {"id": "grid", "type": "grid", "side": "in", "x": 0.0, "y": 0.0},
        {"id": "layer", "type": "layer", "side": "in", "x": 80.0, "y": 0.0},
    ]
    assert nearest_port(ports, (12, 4), 18)["id"] == "grid"
    assert nearest_port(ports, (40, 40), 18) is None
    view = FigureView()
    view.resize(480, 320)
    view.wheelEvent(QWheelEvent(
        QPointF(40, 40), QPointF(40, 40), QPoint(0, 0), QPoint(0, 120),
        Qt.NoButton, Qt.NoModifier, Qt.ScrollUpdate, False,
    ))
    tr = view.transform()
    assert abs(tr.m11() - tr.m22()) < 1e-9, (tr.m11(), tr.m22())
    assert tr.m11() > 1.05


if __name__ == "__main__":
    test_names_cover_search_words()
    test_zero_coordinate_and_old_edge()
    test_off_switch_wins_and_makecpt_needs_no_table()
    test_option_roles_follow_each_module()
    test_cpt_bars_use_real_files()
    test_script_matches_module_meaning()
    test_port_snap_and_even_zoom()
    test_sample_points()
    test_cut_grid_and_dpi_and_export()
    print("ok")
