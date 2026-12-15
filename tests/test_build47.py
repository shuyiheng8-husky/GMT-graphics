# -*- coding: utf-8 -*-
"""Build 4.7 一次性交付的界面回归：工作流页、统一参数状态、投影、图窗。"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["GMT_APP_NO_PERSIST"] = "1"

from PyQt5.QtCore import Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication

APP = QApplication.instance() or QApplication([])

import desktop_app
from desktop_app import MainWindow

WORK = ROOT / "work" / "build47"


def _win():
    win = MainWindow()
    win.resize(1366, 768)
    win.show()
    APP.processEvents()
    return win


def _click_tab(win, index):
    bar = win.flow_tabs.tabBar()
    QTest.mouseClick(bar, Qt.LeftButton, Qt.NoModifier, bar.tabRect(index).center())
    APP.processEvents()


def _modules(win):
    return sorted(n.module for n in win.nodes)


def test_tabs_keep_their_own_nodes_and_undo():
    win = _win()
    win.new_flow()
    win.add_node("grdcut", 60, 60, {})
    win._push_undo()
    win.touch()
    win._add_flow()
    assert win.flow_tabs.count() == 2 and win._flow_index == 1
    assert win.nodes == []
    win._push_undo()
    win.add_node("grdinfo", 80, 80, {})
    win.touch()
    _click_tab(win, 0)
    assert _modules(win) == ["grdcut"]
    _click_tab(win, 1)
    assert _modules(win) == ["grdinfo"], "B 页的节点丢了"
    _click_tab(win, 0)
    _click_tab(win, 1)
    assert _modules(win) == ["grdinfo"]
    # B 的撤销只撤 B 自己的修改
    win.undo()
    assert win.nodes == []
    win.redo()
    assert _modules(win) == ["grdinfo"]
    _click_tab(win, 0)
    assert _modules(win) == ["grdcut"]
    win.close()


def test_rename_close_middle_and_session_restore(tmp_path):
    win = _win()
    win.new_flow()
    win.add_node("grdcut", 60, 60, {})
    win.touch()
    win._add_flow()
    win.add_node("grdinfo", 60, 60, {})
    win.touch()
    win._add_flow()
    win.add_node("makecpt", 60, 60, {})
    win.touch()
    win._set_title("第三页")
    assert win.flow_tabs.tabText(2).startswith("第三页")
    assert win.flow_tabs.tabText(2).endswith("*"), "改过的页要标出未保存"
    # 关中间页（未保存会提示，测试里自动选不保存）
    win._close_flow(1)
    assert win.flow_tabs.count() == 2
    assert win._flow_index == 1 and _modules(win) == ["makecpt"]
    _click_tab(win, 0)
    assert _modules(win) == ["grdcut"]
    # 另存后标题不再带 *，重开内容一致
    saved = tmp_path / "a.gmtflow.json"
    assert win._save_to(str(saved))
    assert not win.flow_tabs.tabText(0).endswith("*")
    assert json.loads(saved.read_text(encoding="utf-8"))["nodes"][0]["module"] == "grdcut"
    # 会话恢复：两页、标题、当前页都回来
    session = tmp_path / "last_session.json"
    session.write_text(json.dumps(win._session_data(), ensure_ascii=False), encoding="utf-8")
    win.close()
    win2 = _win()
    assert win2._restore_session(session)
    assert win2.flow_tabs.count() == 2
    assert win2.flows[1]["title"] == "第三页"
    assert win2.flows[0]["path"] == str(saved)
    assert _modules(win2) == ["grdcut"]
    _click_tab(win2, 1)
    assert _modules(win2) == ["makecpt"]
    win2.open_file(str(saved))
    assert win2.flow_tabs.count() == 3 and _modules(win2) == ["grdcut"]
    win2.close()


def _ctx():
    import server
    return {
        "GMT": server.GMT, "gmt_env": server.gmt_env, "ROOT": server.ROOT,
        "OUTPUT": server.OUTPUT, "UPLOADS": server.UPLOADS, "WORK": server.WORK,
        "Log": server.Log, "run_gmt": server.run_gmt, "catalog": server.MODULE_CATALOG,
        "PIPELINE": server.PIPELINE,
    }


def test_old_project_region_and_projection_follow_the_panel():
    import gmt_modules_ext as ext
    # 独立夹具，避免读取开发者上次退出时的用户工程。
    old = {"version": 1, "nodes": [{"module": "grdimage", "id": "img",
           "fields": {"src_grid": "file", "infile_path": str(ROOT / "sample" / "sample_grid_wpac.grd")}}],
           "edges": []}
    img = next(n for n in old["nodes"] if n["module"] == "grdimage")
    # 复现评审包里的旧工程：专用四界改了，高级页仍是旧值
    img["fields"].update({
        "opt_R": "140/170/10/30", "opt_R_on": "1", "opt_J": "M12c", "opt_J_on": "1",
        "region_w": "148", "region_e": "162", "region_s": "14", "region_n": "26",
        "proj_code": "W", "width_cm": "15", "width_unit": "c",
    })
    migrated, warnings = ext.migrate_workflow(old, _ctx()["catalog"], ROOT)
    assert any(w.startswith("歧义") for w in warnings), warnings
    f = next(n for n in migrated["nodes"] if n["module"] == "grdimage")["fields"]
    assert f["opt_R"] == "148/162/14/26" and f["opt_J"] == "W15c"
    script = ext.workflow_script(_ctx(), migrated)
    assert "-R140/170/10/30" not in script and "-JM12c" not in script
    assert "-R148/162/14/26" in script and "-JW15c" in script
    # 界面：面板改值后高级页、命令预览、保存的快照同步
    win = _win()
    win.load_snap(old, persist=False)
    node = next(n for n in win.nodes if n.module == "grdimage")
    win.select_node(node.id, False)
    APP.processEvents()
    win._set(node, "region_w", "149")
    assert node.fields["opt_R"] == "149/162/14/26"
    assert "-R149/162/14/26" in win.command.toPlainText()
    win._set_proj_code(node, "M")
    APP.processEvents()
    assert node.fields["opt_J"] == "M15c"
    # 高级页反向改，专用字段跟着变
    win._set_opt(node, "R", "1", "150/160/15/25")
    assert node.fields["region_w"] == "150" and node.fields["region_n"] == "25"
    win._set_opt(node, "J", "1", "L155/20/15/25/15c")
    assert node.fields["proj_code"] == "L" and node.fields["proj_lat2"] == "25"
    snap = win.snapshot()
    sf = next(n for n in snap["nodes"] if n["module"] == "grdimage")["fields"]
    assert sf["opt_R"] == "150/160/15/25" and sf["opt_J"] == "L155/20/15/25/15c"
    # 撤销回到上一步
    win.undo()
    node = next(n for n in win.nodes if n.module == "grdimage")
    assert node.fields["opt_J"] == "M15c"
    # 开关关闭以后专用字段不能偷偷打开
    win._set_opt(node, "R", "0", node.fields["opt_R"])
    args = ext._assemble_friendly("grdimage", node.fields)
    assert args["opt_R_on"] == "0"
    win.close()


def test_lambert_needs_all_parameters():
    import gmt_modules_ext as ext
    base = {"proj_code": "L", "width_cm": "15", "width_unit": "c"}
    value, problems = ext.projection_arg(base)
    assert value == "" and len(problems) == 4, problems
    with __import__("pytest").raises(ValueError):
        ext._assemble_friendly("grdimage", dict(base, region_w="148", region_e="162", region_s="14", region_n="26"))
    full = dict(base, proj_lon0="155", proj_lat0="20", proj_lat1="15", proj_lat2="25")
    assert ext.projection_arg(full) == ("L155/20/15/25/15c", [])
    assert ext.parse_projection("L155/20/15/25/15c")["proj_lat1"] == "15"
    assert ext.parse_projection("L15c") is None, "缺参数的 -JL 不能被当成合法投影"
    assert ext.projection_arg({"proj_code": "M", "width_cm": "12"}) == ("M12c", [])
    assert ext.projection_arg({"proj_code": "M", "proj_lat0": "20", "width_cm": "12"})[1]
    assert ext.projection_arg({"proj_code": "U", "proj_zone": "51N", "width_cm": "12"}) == ("U51N/12c", [])
    assert ext.projection_arg({"proj_code": "M", "proj_size_mode": "scale", "proj_scale": "1:5000000"}) == ("m1:5000000", [])
    # 脚本里缺参数时点名节点，退出非零
    spec = {"version": 2, "name": "l", "nodes": [{"id": "g", "module": "grdimage", "x": 0, "y": 0, "fields": dict(
        base, infile_path=str(ROOT / "sample" / "sample_grid_wpac.grd"), src_grid="file",
        region_w="148", region_e="162", region_s="14", region_n="26")}], "edges": []}
    script = ext.workflow_script(_ctx(), spec)
    assert "exit 1" in script and "grdimage" in script and "-JL15c" not in script
    # 用 GMT 真画一次有效的兰勃特
    spec["nodes"][0]["fields"].update(proj_lon0="155", proj_lat0="20", proj_lat1="15", proj_lat2="25")
    res = ext.run_workflow(_ctx(), dict(spec, dpi=72))
    assert res["ok"], res.get("log")
    argv = " ".join(str(a) for a in (res.get("node_detail") or {}).get("g", {}).get("argv") or [])
    assert Path(res["figures"][0]["paths"]["png"]).stat().st_size > 1000


def _figure(name, region, title):
    import gmt_modules_ext as ext
    w, e, s, n = region
    spec = {"version": 2, "name": name, "dpi": 72, "nodes": [{"id": "g", "module": "grdimage", "x": 0, "y": 0, "fields": {
        "infile_path": str(ROOT / "sample" / "sample_grid_wpac.grd"), "src_grid": "file",
        "region_w": w, "region_e": e, "region_s": s, "region_n": n, "proj_code": "M", "width_cm": "10",
        "cpt_name": "geo", "show_frame": "1", "opt_B": "af+t" + title, "opt_B_on": "1"}}], "edges": []}
    res = ext.run_workflow(_ctx(), spec)
    assert res["ok"], res.get("log")
    return res["figures"][0]


def test_closing_figure_a_leaves_everything_on_b(monkeypatch, tmp_path):
    import hashlib
    from PyQt5.QtWidgets import QFileDialog
    win = _win()
    viewer = win.viewer
    fa = _figure("图A", ("140", "170", "10", "30"), "A")
    fb = _figure("图B", ("148", "162", "14", "26"), "B")
    viewer.add_figure(fa)
    viewer.add_figure(fb)
    viewer.tabs.setCurrentIndex(0)
    APP.processEvents()
    assert viewer.meta_name.text() == "图A"
    viewer._close_tab(0)
    APP.processEvents()
    rec = viewer._current()
    assert rec["name"] == "图B" and viewer.meta_name.text() == "图B"
    assert viewer.name_edit.text().startswith("图B")
    assert "148" in viewer.meta_lon.text() or "148" in viewer.meta_lon.text().replace("°", "")
    out_png = tmp_path / "导出.png"
    out_pdf = tmp_path / "导出.pdf"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(out_png), "")))
    viewer.dpi.setCurrentIndex(max(0, viewer.dpi.findText("72", Qt.MatchStartsWith)))
    viewer._save_copy(fb["paths"]["png"], "png", rec)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", staticmethod(lambda *a, **k: (str(out_pdf), "")))
    viewer.export("pdf")
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    assert sha(out_png) == sha(fb["paths"]["png"]) != sha(fa["paths"]["png"])
    assert sha(out_pdf) == sha(fb["paths"]["pdf"]) != sha(fa["paths"]["pdf"])
    viewer._close_tab(0)
    assert viewer.meta_name.text() == "—" and viewer._current() is None
    win.close()


def test_cancel_close_keeps_the_tab(monkeypatch):
    win = _win()
    win.new_flow()
    win.add_node("grdcut", 60, 60, {})
    win.touch()
    win._add_flow()
    win.add_node("grdinfo", 60, 60, {})
    win.touch()
    monkeypatch.setattr(win, "_ask_unsaved", lambda title: "cancel")
    win._close_flow(0)
    assert win.flow_tabs.count() == 2
    _click_tab(win, 0)
    assert _modules(win) == ["grdcut"]
    win.close()


def test_classic_lambert_and_west_help():
    import server
    from PyQt5.QtGui import QContextMenuEvent
    from PyQt5.QtCore import QPoint
    dlg = desktop_app.ClassicDialog()
    dlg.show()
    dlg.proj.setCurrentIndex(dlg.proj.findData("L"))
    dlg.accept()
    assert dlg.result() == 0
    for k, value in zip(("lon0", "lat0", "lat1", "lat2"), ("155", "20", "15", "25")):
        assert dlg.lambert[k].isVisible()
        dlg.lambert[k].setText(value)
    assert server.build_J(dlg.fields(), 148, 162, 14, 26) == "-JL155/20/15/25/15c"
    APP.sendEvent(dlg.west, QContextMenuEvent(QContextMenuEvent.Mouse, QPoint(2,2)))
    assert "西界" in dlg.hint.toPlainText()
    dlg.proj.setCurrentIndex(dlg.proj.findData("M"))
    assert "lon0" not in dlg.fields()
    dlg.close()
