# -*- coding: utf-8 -*-
"""帮助库覆盖率与全模块右键遍历：158 个模块、2608 个参数、每个控件第一次右键就出中文说明。"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["GMT_APP_NO_PERSIST"] = "1"

from PyQt5.QtCore import QPoint, Qt
from PyQt5.QtGui import QContextMenuEvent
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QLabel, QLineEdit, QListWidget,
    QPushButton, QSpinBox,
)

APP = QApplication.instance() or QApplication([])

import desktop_app
import gmt_semantics
from desktop_app import MainWindow

WORK = ROOT / "work" / "build47"
BANNED = ("尚未逐条核对", "目录缺说明", "目录没有这个参数的说明")
SECTIONS = ("zh", "fill", "unit", "range", "unset", "depends", "example", "errors", "orig")
CONTROLS = (QLabel, QLineEdit, QComboBox, QCheckBox, QSpinBox, QDoubleSpinBox, QPushButton, QListWidget)
_HAN = re.compile(r"[\u4e00-\u9fff]")


def test_help_library_covers_every_module_and_parameter():
    data = gmt_semantics.help_data()
    cat = json.loads((ROOT / "module_catalog.json").read_text(encoding="utf-8"))
    names = [m["name"] for m in cat["modules"]]
    assert len(names) == 158
    assert sorted(data["modules"]) == sorted(names)
    for name in names:
        info = data["modules"][name]
        assert _HAN.search(info["cn"]) and _HAN.search(info["brief"]), name
    expected = {f"{m['name']}:{o['flag']}" for m in cat["modules"] for o in m.get("options") or [] if o.get("flag")}
    assert len(expected) == 2608
    assert set(data["params"]) == expected
    for key, entry in data["params"].items():
        for sec in SECTIONS:
            assert str(entry.get(sec) or "").strip(), (key, sec)
        assert _HAN.search(entry["zh"]), key
        for sec in SECTIONS[:-1]:
            assert _HAN.search(entry[sec]) or sec == "example", (key, sec)
    pos = {f"{m['name']}:{p['id']}" for m in cat["modules"] for p in m.get("positionals") or []}
    assert pos <= set(data["positionals"])
    blob = json.dumps(data, ensure_ascii=False)
    for word in BANNED:
        assert word not in blob, word
    assert sorted(data["skipped"]) == ["docs:o", "gmtinfo:R", "gmtselect:j", "grdcut:j"]
    for key in data["skipped"]:
        name, flag = key.split(":")
        assert all(row["flag"] != flag for row in gmt_semantics.views(name)), key


def test_views_and_packets_have_no_placeholder():
    cat = json.loads((ROOT / "module_catalog.json").read_text(encoding="utf-8"))
    for m in cat["modules"]:
        for row in gmt_semantics.views(m["name"]):
            assert _HAN.search(row["zh"]), (m["name"], row["flag"])
            text = desktop_app.help_text(m["name"], row["flag"])
            for word in BANNED:
                assert word not in text
            for label in ("用途与作用", "怎么填", "单位", "取值范围", "不填时", "依赖与冲突", "示例", "常见错误", "GMT 原文"):
                assert f"【{label}】" in text, (m["name"], row["flag"], label)


def _controls(win):
    out = []
    for layout in (win.common_layout, win.adv_layout):
        host = layout.parentWidget()
        out += [w for w in host.findChildren(CONTROLS) if w.parentWidget() is not None]
    return out


def test_right_click_every_control_in_every_module():
    win = MainWindow()
    win.resize(1366, 768)
    win.show()
    APP.processEvents()
    for n in list(win.nodes):
        win.sel_nodes = {n.id}
        win.delete_selection()
    report = {"modules": 0, "controls": 0, "param_rows": 0, "param_hits": 0, "fails": [], "per_module": {}}
    for m in desktop_app._catalog()["modules"]:
        name = m["name"]
        node = win.add_node(name, 0, 0)
        win.select_node(node.id, False)
        APP.processEvents()
        shown = {row["flag"] for row in gmt_semantics.views(name)}
        hit_flags, count = set(), 0
        for w in _controls(win):
            count += 1
            if w.contextMenuPolicy() != Qt.CustomContextMenu or not w.property("help_module"):
                report["fails"].append(f"{name}: {type(w).__name__} '{getattr(w, 'text', lambda: '')()}' 没有右键说明")
                continue
            win.help_win.edit.setPlainText("")
            pos = QPoint(2, 2)
            target = w.viewport() if isinstance(w, QListWidget) else w
            event = QContextMenuEvent(QContextMenuEvent.Mouse, pos, target.mapToGlobal(pos))
            QApplication.sendEvent(target, event)
            text = win.help_win.edit.toPlainText()
            expected = desktop_app.help_text(name, w.property("help_flag") or None, w.property("help_key") or None)
            if text != expected or name not in text or not _HAN.search(text) or any(b in text for b in BANNED):
                report["fails"].append(f"{name}: {type(w).__name__} 右键后说明不完整")
                continue
            flag = w.property("help_flag") or ""
            if flag and not w.property("help_key") and "【用途与作用】" not in text:
                report["fails"].append(f"{name}: -{flag} 没有十项说明")
            if flag:
                hit_flags.add(flag)
        rows = [f for f in shown if f not in desktop_app.SKIP_UI]
        missed = [f for f in rows if f not in hit_flags and f not in gmt_semantics.consumed_flags(name)]
        if missed:
            report["fails"].append(f"{name}: 参数行没有右键入口 {missed}")
        report["modules"] += 1
        report["controls"] += count
        report["param_rows"] += len(rows)
        report["param_hits"] += len([f for f in rows if f in hit_flags or f in gmt_semantics.consumed_flags(name)])
        report["per_module"][name] = count
        win.sel_nodes = {node.id}
        win.delete_selection()
        APP.processEvents()
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "rclick_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    win.close()
    assert report["modules"] == 158
    assert not report["fails"], report["fails"][:20]
    assert report["param_hits"] == report["param_rows"]


def test_f1_ports_and_library_entries():
    win = MainWindow()
    win.show()
    APP.processEvents()
    node = next(n for n in win.nodes if n.module == "grdimage")
    win.select_node(node.id, False)
    APP.processEvents()
    edit = next(w for w in win.common_layout.parentWidget().findChildren(QLineEdit) if w.property("help_key") == "region_w")
    edit.setFocus()
    APP.processEvents()
    win.help_win.edit.setPlainText("")
    win.help_under_cursor()
    assert "地图范围的西界" in win.help_win.edit.toPlainText()
    for m in desktop_app._catalog()["modules"]:
        win.show_help(m["name"], None)
        text = win.help_win.edit.toPlainText()
        assert gmt_semantics.module_help(m["name"])["brief"] in text
        ports = desktop_app.gmt_modules_ext.module_ports(m)
        for p in ports["in"]:
            win.show_port_help(m["name"], {"side": "in", "type": p["type"], "label": p["label"], "id": p["id"]})
            assert win.help_win.edit.toPlainText().strip()
    win.show_manual("shortcuts")
    assert "F1" in win.help_win.edit.toPlainText()
    win.help_win.pin.setChecked(True)
    assert win.help_win.windowFlags() & Qt.WindowStaysOnTopHint
    win.help_win.find.setText("coast -C")
    win.help_win._lookup()
    assert "湖泊" in win.help_win.edit.toPlainText()
    win.close()
