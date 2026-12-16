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
    spec=json.loads((ROOT/"examples"/(module+".gmtflow.json")).read_text(encoding="utf-8"))
    spec,_=ext.migrate_workflow(spec,gui._ctx()["catalog"],ROOT)
    out=ROOT/"work"/"parameter-check"
    out.mkdir(parents=True,exist_ok=True)
    records={}
    images={}
    f=next(n for n in spec["nodes"] if n["module"]==module)["fields"]
    for suffix in (None,"0","1","2","0+p0.5p,black","0/0.5p,black"):
        if suffix is not None:
            f.update(opt_T_on="1",opt_T=suffix)
        res=ext.run_workflow(gui._ctx(),spec)
        assert res["ok"],res["log"]
        image=res["figures"][0]["paths"]["png"]
        with Image.open(image) as png:
            im=png.convert("RGB")
            assert min(im.size)>100 and im.convert("L").getextrema()[0]<80
            images[suffix]=im.tobytes()
        records[str(suffix)]=res["log"]
    assert len(set(images[k] for k in (None,"0","1","2")))==4
    assert images["0+p0.5p,black"]==images["0/0.5p,black"]
    (out/(module+".json")).write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")


def test_depth_cpt_node():
    spec=json.loads((ROOT/"examples/depth.gmtflow.json").read_text(encoding="utf-8"))
    spec,_=ext.migrate_workflow(spec,gui._ctx()["catalog"],ROOT)
    res=ext.run_workflow(gui._ctx(),spec)
    assert res["ok"],res["log"]
    assert "gmt makecpt" in res["log"] and "gmt colorbar" in res["log"]
    with Image.open(res["figures"][0]["paths"]["png"]) as image:
        # Check event colours against the corresponding colourbar intervals,
        # independent of antialiasing and the number of intermediate colours.
        from collections import Counter
        im=image.convert("RGB")
        w,h=im.size
        def saturated(box):
            return Counter(p for p in im.crop(box).getdata() if max(p)-min(p)>65)
        legend=saturated((0,int(.86*h),w,h))
        colors=sorted((p for p,count in legend.most_common(8)),key=lambda p:
                      min(x for x in range(w) if any(im.getpixel((x,y))==p for y in range(int(h*.86),h))))
        assert len(colors)==8
        for x,index in ((.31,0),(.53,2),(.74,7)):
            region=saturated((int((x-.08)*w),int(.25*h),int((x+.08)*w),int(.6*h)))
            assert region and region.most_common(1)[0][0]==colors[index], (x,index,region.most_common(2),colors)
    assert ext.depth_range(spec["nodes"][1]["fields"])==(12.0,35.0)
    assert ext.depth_range(dict(spec["nodes"][1]["fields"],opt_D="0/30"))==(12.0,20.0)
    with pytest.raises(ValueError):
        ext.depth_range(dict(spec["nodes"][1]["fields"],opt_i="1,0,2:6"))
