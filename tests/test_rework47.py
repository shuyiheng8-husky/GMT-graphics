# -*- coding: utf-8 -*-
"""这一轮返工的可重复检查。每条都核对结果，不把注释当通过。"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import server
import gmt_modules_ext
import cpt_colors


def ctx():
    return {
        "GMT": server.GMT, "gmt_env": server.gmt_env, "ROOT": server.ROOT,
        "OUTPUT": server.OUTPUT, "UPLOADS": server.UPLOADS, "WORK": server.WORK,
        "Log": server.Log, "run_gmt": server.run_gmt, "catalog": server.MODULE_CATALOG,
        "PIPELINE": server.PIPELINE,
    }


def test_old_selftest_policy_is_wrong_and_new_one_is_not():
    from desktop_app import selftest_exit

    def previous_round_always_zero(**_ignored):
        return 0

    assert previous_round_always_zero(viewer_visible=False, png_ok=False) == 0
    assert selftest_exit("run", viewer_visible=False, png_ok=False, pdf_ok=False) == 3
    assert selftest_exit("run", viewer_visible=True, png_ok=False, pdf_ok=False) == 4
    assert selftest_exit("run", viewer_visible=True, png_ok=True, pdf_ok=False) == 5
    assert selftest_exit("run", viewer_visible=True, png_ok=True, pdf_ok=True) == 0
    assert selftest_exit("missing", failed_nodes=0) == 1
    assert selftest_exit("missing", failed_nodes=1) == 2


def test_slash_rgb_is_not_scaled():
    text = "0 1/0/0 1 1/0/0\nB 0/0/255\nF red\nN gray10\n"
    parsed = cpt_colors.parse_cpt_full(text)
    seg = parsed["segments"][0]
    assert seg[1] == (1, 0, 0), seg
    assert seg[3] == (1, 0, 0), seg
    assert parsed["specials"]["B"] == (0, 0, 255)
    assert parsed["specials"]["F"] == (255, 0, 0)
    assert parsed["specials"]["N"] == (10, 10, 10)
    hsv = "# COLOR_MODEL = HSV\n0 0/1/1 1 120/1/1\n"
    hsv_parsed = cpt_colors.parse_cpt_full(hsv)
    mid = cpt_colors.sample_segments(hsv_parsed["segments"], 3, hsv_parsed["model"])[1]
    assert mid[0] > 200 and mid[1] > 200 and mid[2] < 40, mid
    empty = ROOT / "work" / "empty.cpt"
    empty.parent.mkdir(parents=True, exist_ok=True)
    empty.write_text("# not a color table\n", encoding="utf-8")
    try:
        cpt_colors.import_cpt(empty, ROOT)
    except ValueError as exc:
        assert "色段" in str(exc)
    else:
        raise AssertionError("没有色段的文件不该导入成功")


def test_custom_geo_does_not_replace_builtin():
    cpt_colors.load_library(ROOT)
    src = ROOT / "work" / "geo.cpt"
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_text("0 1/0/0 1 1/0/0\n", encoding="utf-8")
    try:
        cpt_colors.import_cpt(src, ROOT, replace=False)
        raised = False
    except FileExistsError:
        raised = True
    if not raised:
        # 第一次导入没有同名文件，再导一次必须询问而不是覆盖
        try:
            cpt_colors.import_cpt(src, ROOT, replace=False)
        except FileExistsError:
            raised = True
    assert raised
    item = cpt_colors.import_cpt(src, ROOT, replace=True)
    assert item["value"] == "cpt_user/geo"
    assert item["samples"][0] == (1, 0, 0)
    builtin = cpt_colors.find(ROOT, "geo")
    assert builtin["samples"][0] == (0, 0, 0)
    assert builtin["source"] == "内置"
    resolved = cpt_colors.resolve_for_gmt(ROOT, "cpt_user/geo")
    assert Path(resolved).is_file()
    assert Path(resolved).read_text(encoding="utf-8").startswith("0 1/0/0")
    other = ROOT / "work" / "elsewhere"
    other.mkdir(parents=True, exist_ok=True)
    os.chdir(other)
    again = cpt_colors.resolve_for_gmt(ROOT, "cpt_user/geo")
    assert Path(again).resolve() == Path(resolved).resolve()
    os.chdir(ROOT)


def test_project_and_grdinfo_ports():
    cat = server.MODULE_CATALOG
    project = gmt_modules_ext.module_by_name(cat, "project")
    info = gmt_modules_ext.module_by_name(cat, "grdinfo")
    pp = gmt_modules_ext.module_ports(project)
    ip = gmt_modules_ext.module_ports(info)
    assert all(p["type"] != "grid" for p in pp["out"]), pp
    assert any(p["type"] == "table" for p in pp["out"])
    assert all(p["type"] != "grid" for p in ip["out"]), ip
    assert any(p["type"] == "text" for p in ip["out"])
    fields = {"opt_C": "150/20", "opt_C_on": "1", "opt_E": "160/25", "opt_E_on": "1", "opt_G": "10", "opt_G_on": "1", "opt_Q_on": "1"}
    args, _ = gmt_modules_ext.build_module_command(project, fields, {}, ROOT, "t")
    assert "-C150/20" in args and "-E160/25" in args and "-G10" in args and "-Q" in args
    assert not any(a.endswith(".grd") for a in args)
    brief = __import__("gmt_semantics").help_packet("project")
    assert "测线" in brief["function"]
    assert "网格" in __import__("gmt_semantics").help_packet("surface")["function"]
    assert "阴影" in __import__("gmt_semantics").help_packet("grdgradient")["function"]


def test_intensity_file_does_not_replace_grid():
    cat = server.MODULE_CATALOG
    mod = gmt_modules_ext.module_by_name(cat, "grdimage")
    main = str(ROOT / "sample" / "sample_grid_wpac.grd")
    shade = str(ROOT / "sample" / "wpac_120_160_10m.grd")
    fields = {
        "infile_path": main, "src_grid": "file",
        "intensity_path": shade, "src_intensity": "file", "hillshade": "1",
        "cpt_name": "geo", "proj_code": "M", "width_cm": "8", "width_unit": "c",
        "region_w": "140", "region_e": "170", "region_s": "10", "region_n": "30",
        "show_frame": "1",
    }
    assembled = gmt_modules_ext._assemble_friendly("grdimage", fields)
    applied = gmt_modules_ext._apply_ports(mod, assembled, [], {}, {})
    assert applied["infile_path"] == main
    assert applied["opt_I"] == shade
    args, _ = gmt_modules_ext.build_module_command(mod, applied, {}, ROOT, "t")
    assert main in args
    assert any(a.startswith("-I") and shade in a for a in args)
    off = dict(fields)
    off["hillshade"] = "0"
    applied_off = gmt_modules_ext._apply_ports(mod, gmt_modules_ext._assemble_friendly("grdimage", off), [], {}, {})
    assert applied_off["infile_path"] == main
    assert str(applied_off.get("opt_I_on")) == "0"
    args_off, _ = gmt_modules_ext.build_module_command(mod, applied_off, {}, ROOT, "t")
    assert not any(a.startswith("-I") for a in args_off)
    assert main in args_off


def test_script_runs_in_a_new_directory():
    spec = {
        "name": "色标", "dpi": 120,
        "nodes": [{"id": "m", "module": "makecpt", "fields": {"cpt_name": "geo", "cpt_range": "-2000/2000"}}],
        "edges": [],
    }
    text = gmt_modules_ext.workflow_script(ctx(), spec)
    assert 'mkdir -p "$WORK/job"' in text and "exit 1" not in text
    assert 'cd "$WORK"' in text
    dest = ROOT / "work" / "script_run"
    if dest.exists():
        import shutil
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    script = dest / "flow.sh"
    script.write_text(text, encoding="utf-8", newline="\n")
    bash = _bash()
    env = os.environ.copy()
    env["PATH"] = str(ROOT / "gmt" / "bin") + os.pathsep + env.get("PATH", "")
    proc = subprocess.run([bash, "flow.sh"], cwd=dest, env=env, capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    made = list((dest / "job").glob("*.cpt"))
    assert made and made[0].stat().st_size > 20
    rows = [line.split() for line in made[0].read_text().splitlines()
            if line and line[0] not in "#BFN"]
    assert float(rows[0][0]) == -2000 and float(rows[-1][2]) == 2000
    assert all(float(a[2]) == float(b[0]) for a, b in zip(rows, rows[1:]))


def test_mouse_hits_three_pixels_and_keeps_the_old_wire():
    from PyQt5.QtCore import QEvent, QPoint, QPointF, Qt
    from PyQt5.QtGui import QMouseEvent
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from desktop_app import MainWindow
    win = MainWindow()
    win._allow_persist = False
    win.resize(1440, 860)
    win.canvas.resize(900, 640)
    app.processEvents()
    win.new_flow()
    cut = win.add_node("grdcut", 40, 80)
    image = win.add_node("grdimage", 420, 80)
    other = win.add_node("grdimage", 420, 280)
    table = win.add_node("project", 40, 460)
    app.processEvents()

    def scene_port(node, side, ptype):
        item = win.node_items[node.id]
        geom = next(g for g in item.geom if g["side"] == side and g["type"] == ptype)
        return item.mapToScene(geom["pt"])

    def fire(kind, scene_pt, dx=0, dy=0):
        view = win.canvas.mapFromScene(scene_pt) + QPoint(dx, dy)
        ev = QMouseEvent(kind, QPointF(view), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
        if kind == QEvent.MouseButtonPress:
            win.canvas.mousePressEvent(ev)
        elif kind == QEvent.MouseMove:
            win.canvas.mouseMoveEvent(ev)
        else:
            win.canvas.mouseReleaseEvent(ev)

    src = scene_port(cut, "out", "grid")
    fire(QEvent.MouseButtonPress, src, 30, 0)
    assert not win.canvas._wire, "30 像素外不该起线"
    fire(QEvent.MouseButtonPress, src, 3, 0)
    assert win.canvas._wire, "端口中心右侧 3 像素必须能起线"
    dst = scene_port(image, "in", "grid")
    fire(QEvent.MouseMove, dst)
    fire(QEvent.MouseButtonRelease, dst)
    assert any(e.src == cut.id and e.dst == image.id for e in win.edges)

    win.canvas.scale(0.62, 0.62)
    app.processEvents()
    fire(QEvent.MouseButtonPress, scene_port(cut, "out", "grid"), 3, 0)
    assert win.canvas._wire, "缩小后 3 个屏幕像素仍要能起线"
    fire(QEvent.MouseButtonRelease, scene_port(cut, "out", "grid"), 80, 80)
    assert win.canvas._wire is None
    win.canvas.resetTransform()
    app.processEvents()

    linked = next(e for e in win.edges if e.dst == image.id)
    fire(QEvent.MouseButtonPress, scene_port(image, "in", "grid"))
    assert win.canvas._wire and win.canvas._wire.get("hold_edge") == linked.id
    fire(QEvent.MouseButtonRelease, scene_port(image, "in", "grid"), 120, 0)
    assert any(e.id == linked.id for e in win.edges), "空白处松开必须留着原线"

    fire(QEvent.MouseButtonPress, scene_port(image, "in", "grid"))
    from PyQt5.QtGui import QKeyEvent
    win.canvas.keyPressEvent(QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
    assert any(e.id == linked.id for e in win.edges)

    fire(QEvent.MouseButtonPress, scene_port(image, "in", "grid"))
    fire(QEvent.MouseButtonRelease, scene_port(table, "in", "table"))
    assert any(e.id == linked.id for e in win.edges), "类型不对必须留着原线"

    fire(QEvent.MouseButtonPress, scene_port(image, "in", "grid"))
    new_dst = scene_port(other, "in", "grid")
    fire(QEvent.MouseMove, new_dst)
    fire(QEvent.MouseButtonRelease, new_dst)
    assert any(e.src == cut.id and e.dst == other.id for e in win.edges)
    assert not any(e.dst == image.id for e in win.edges)
    win.undo()
    assert any(e.dst == image.id for e in win.edges), "撤销一次必须回到原来的线"
    assert not any(e.dst == other.id for e in win.edges)

    snap = json.loads(json.dumps(win.snapshot()))
    win.new_flow()
    win.load_snap(snap, persist=False)
    assert any(e.src == cut.id and e.dst == image.id for e in win.edges)
    win.close()


def test_chinese_path_is_staged():
    folder = ROOT / "work" / "中文 目录"
    folder.mkdir(parents=True, exist_ok=True)
    src = folder / "网格.grd"
    if not src.exists():
        import shutil
        shutil.copy2(ROOT / "sample" / "sample_grid_wpac.grd", src)
    args, work, info = gmt_modules_ext.stage_call(["grdinfo", str(src), "-C"], ROOT / "work")
    assert info
    assert Path(args[1]).is_file()
    assert not any(ord(ch) > 127 for ch in args[1])
    assert info["map"][args[1]] == str(src.resolve())


def test_live_project_grdinfo_and_shade():
    gmt = server.GMT
    env = server.gmt_env()
    work = ROOT / "work" / "live47"
    if work.exists():
        import shutil
        shutil.rmtree(work)
    work.mkdir(parents=True)
    track = work / "track.txt"
    proc = subprocess.run(
        [gmt, "project", "-C150/20", "-E160/25", "-G10", "-Q"],
        cwd=work, env=env, capture_output=True,
    )
    assert proc.returncode == 0, proc.stderr
    track.write_bytes(proc.stdout)
    rows = [line.split() for line in track.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip() and not line.startswith(">") ]
    assert len(rows) >= 2, track.read_text(encoding="utf-8")[:200]
    assert abs(float(rows[0][0]) - 150) < 0.2 and abs(float(rows[0][1]) - 20) < 0.2
    grid = ROOT / "sample" / "sample_grid_wpac.grd"
    info = subprocess.run([gmt, "grdinfo", str(grid), "-C"], cwd=work, env=env, capture_output=True, text=True)
    assert info.returncode == 0, info.stderr
    nums = []
    for part in info.stdout.split():
        try:
            nums.append(float(part))
        except ValueError:
            continue
    assert nums[0] == 140 and nums[1] == 170 and nums[2] == 10 and nums[3] == 30, nums[:8]
    shade = work / "shade.nc"
    grad = subprocess.run(
        [gmt, "grdgradient", str(grid), "-A315", "-Nt1", "-G" + str(shade)],
        cwd=work, env=env, capture_output=True, text=True,
    )
    assert grad.returncode == 0, grad.stderr
    cat = server.MODULE_CATALOG
    mod = gmt_modules_ext.module_by_name(cat, "grdimage")
    fields = {
        "infile_path": str(grid), "src_grid": "file",
        "intensity_path": str(shade), "src_intensity": "file", "hillshade": "1",
        "cpt_name": "geo", "proj_code": "M", "width_cm": "8", "width_unit": "c",
        "region_w": "140", "region_e": "170", "region_s": "10", "region_n": "30",
        "show_frame": "0",
    }
    applied = gmt_modules_ext._apply_ports(mod, gmt_modules_ext._assemble_friendly("grdimage", fields), [], {}, {})
    args, _ = gmt_modules_ext.build_module_command(mod, applied, {}, ROOT, "live")
    assert str(grid) in args and any(a.startswith("-I") and str(shade) in a for a in args)
    subprocess.run([gmt, "begin", "plain", "png", "E120"], cwd=work, env=env, check=True)
    subprocess.run([gmt, "grdimage", str(grid), "-Cgeo", "-R140/170/10/30", "-JM8c"], cwd=work, env=env, check=True)
    subprocess.run([gmt, "end"], cwd=work, env=env, check=True)
    subprocess.run([gmt, "begin", "shaded", "png", "E120"], cwd=work, env=env, check=True)
    subprocess.run([gmt, "grdimage", *args], cwd=work, env=env, check=True)
    subprocess.run([gmt, "end"], cwd=work, env=env, check=True)
    plain = (work / "plain.png").read_bytes()
    shaded = (work / "shaded.png").read_bytes()
    assert plain != shaded
    assert abs(_png_size(plain)[0] - _png_size(shaded)[0]) <= 2


def _png_size(data: bytes) -> tuple[int, int]:
    assert data[1:4] == b"PNG"
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def _bash() -> str:
    found = []
    try:
        proc = subprocess.run(["where.exe", "git"], capture_output=True, text=True)
        for line in (proc.stdout or "").splitlines():
            git = Path(line.strip())
            found.append(str(git.parent.parent / "bin" / "bash.exe"))
    except OSError:
        pass
    for cand in ["bash", r"D:\Git\bin\bash.exe", r"C:\Program Files\Git\bin\bash.exe", *found]:
        if not cand:
            continue
        try:
            proc = subprocess.run([cand, "--version"], capture_output=True, text=True)
        except OSError:
            continue
        if proc.returncode == 0:
            return cand
    raise AssertionError("这台机器没有 bash，脚本没法按声明的 shell 跑")


if __name__ == "__main__":
    test_old_selftest_policy_is_wrong_and_new_one_is_not()
    test_slash_rgb_is_not_scaled()
    test_custom_geo_does_not_replace_builtin()
    test_project_and_grdinfo_ports()
    test_intensity_file_does_not_replace_grid()
    test_script_runs_in_a_new_directory()
    test_chinese_path_is_staged()
    test_mouse_hits_three_pixels_and_keeps_the_old_wire()
    test_live_project_grdinfo_and_shade()
    print("rework47 ok")
