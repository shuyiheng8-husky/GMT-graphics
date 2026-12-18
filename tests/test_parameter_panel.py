"""操作控件，检查命令与 GMT 6.7 实际渲染。"""
from pathlib import Path
import json, os, sys
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
os.environ["GMT_APP_NO_PERSIST"]="1"
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from PyQt5.QtWidgets import QApplication,QPushButton,QLineEdit
from PyQt5.QtTest import QTest
from PyQt5.QtCore import Qt
from PIL import Image
import pytest
import desktop_app as gui
import gmt_semantics as sem
import gmt_modules_ext as ext

app=QApplication.instance() or QApplication([])


def test_actions_roundtrip():
    w=gui.MainWindow()
    w.resize(1366,768)
    w.show()
    w.open_file(str(ROOT/"examples/meca.gmtflow.json"))
    node=next(n for n in w.nodes if n.module=="meca")
    def select():
        w.select_node(node.id,False)
        app.processEvents()
    def click(flag,text):
        btn=next(b for b in w.common.findChildren(QPushButton)
                 if b.property("help_flag")==flag and b.text()==text)
        QTest.mouseClick(btn,Qt.LeftButton)
        app.processEvents()
    select()
    for flag,label,val in [("U","显示时间",""),("c","下一幅",""),("X","向右 5 mm","0.5c"),("Y","向下 5 mm","-0.5c"),("T","双节面","0"),("t","半透明","50")]:
        w.param_search.setText("-"+flag)
        app.processEvents()
        click(flag,label)
        assert "-"+flag+val in w.command.toPlainText().split()
        select()
        click(flag,"清除")
        assert "-"+flag+val not in w.command.toPlainText().split()
    edit=next(t for t in w.common.findChildren(QLineEdit) if t.property("help_flag")=="t")
    QTest.keyClicks(edit,"101")
    QTest.keyClick(edit,Qt.Key_Return)
    assert "0–100" in w.command.toPlainText()
    w.close()


def test_shared_semantics():
    data=sem.help_data()["params"]
    for key,e in data.items():
        if key.endswith(":X") and e.get("check")=="shift":
            y=data[key[:-1]+"Y"]
            assert "垂直" in y["title"] and "水平" in e["title"]
            assert "-Y" not in e["syntax"] and "-X" not in y["syntax"]
    assert "海岸" in data["coast:D"]["title"]
    assert data["surface:T"]["title"]=="曲面张力"
    assert "透明" not in data["surface:T"]["zh"]
    for name in ("meca","coupe"):
        for flag in "TUWXYcpt":
            opt=data[name+":"+flag]
            assert opt["picks"] and "GMT 没有硬性" not in opt["range"]
            assert "原文没有" not in opt["unset"]
        assert "cpt" in [p["type"] for p in ext.module_ports(sem.module(name))["in"]]


@pytest.mark.parametrize("module",["meca","coupe"])
def test_nodal_planes(module):
    from desktop_checks import nodal_planes
    nodal_planes(module)


def test_depth_cpt_node():
    from desktop_checks import depth_cpt_node
    depth_cpt_node()
