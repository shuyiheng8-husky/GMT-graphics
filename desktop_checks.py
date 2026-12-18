"""Shared desktop regression checks, also executed inside the packaged EXE."""
import json,re,sys,traceback
from pathlib import Path
from PIL import Image
from PyQt5.QtCore import QPoint,Qt
from PyQt5.QtGui import QContextMenuEvent
from PyQt5.QtWidgets import (QApplication,QCheckBox,QComboBox,QDoubleSpinBox,QLabel,QLineEdit,QListWidget,QPushButton,QSpinBox)
import gmt_semantics
import gmt_modules_ext as ext
import server
if getattr(sys,"frozen",False) or hasattr(sys.modules["__main__"],"MainWindow"):
    import __main__ as gui
else:
    import desktop_app as gui
desktop_app=gui
MainWindow=gui.MainWindow
ROOT=server.ROOT
WORK=ROOT/"work"/"parameter-check"
APP=QApplication.instance()
BANNED = ("尚未逐条核对", "目录缺说明", "目录没有这个参数的说明")
SECTIONS = ("zh", "fill", "unit", "range", "unset", "depends", "example", "errors", "orig")
CONTROLS = (QLabel, QLineEdit, QComboBox, QCheckBox, QSpinBox, QDoubleSpinBox, QPushButton, QListWidget)
_HAN = re.compile(r"[\u4e00-\u9fff]")


def _controls(win):
    out = []
    for layout in (win.common_layout, win.adv_layout):
        host = layout.parentWidget()
        out += [w for w in host.findChildren(CONTROLS) if w.parentWidget() is not None]
    return out


def right_click():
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


def nodal_planes(module):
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


def depth_cpt_node():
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

    try:
        ext.depth_range(dict(spec["nodes"][1]["fields"],opt_i="1,0,2:6"))
    except ValueError:
        pass
    else:
        raise AssertionError("存在列变换时误用了原始深度。")
    (WORK/"depth.json").write_text(json.dumps(dict(colors=colors,log=res["log"]),ensure_ascii=False),encoding="utf8")


def full_trace():
    # Independent positive control for the actual fzblender, with measured
    # widths. The original 024 fixtures have no usable quality weights.
    import subprocess,shutil
    WORK.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(ROOT/"packaging/census_fixtures/signal_analysis.txt",WORK/"signal_analysis.txt")
    output=WORK/"signal_blend.txt"
    output.unlink(missing_ok=True)
    argv=[server.GMT,"fzblender","-Tsignal","-Sd","-Fg100"]
    r=subprocess.run(argv,cwd=WORK,env=server.gmt_env(),capture_output=True,timeout=45)
    err=r.stderr.decode("utf8","replace")
    result={"command":argv,"code":r.returncode,"stderr":err}
    (WORK/"trace.json").write_text(json.dumps(result,ensure_ascii=False),encoding="utf8")
    assert ext.judge_result("fzblender",r.returncode,err)[0]==0,err
    rows=[line.split() for line in output.read_text().splitlines() if line and line[0] not in "#>"]
    assert len(rows)>=5 and all(abs(float(row[1])-15)<0.05 and float(row[4])>0 for row in rows),rows
    result["output"]=rows
    (WORK/"trace.json").write_text(json.dumps(result,ensure_ascii=False),encoding="utf8")


def run():
    WORK.mkdir(parents=True,exist_ok=True)
    results={}
    for name,task in [("meca",lambda:nodal_planes("meca")),("coupe",lambda:nodal_planes("coupe")),
                      ("depth",depth_cpt_node),("native_fzblender",full_trace),("controls",right_click)]:
        try:
            task()
            results[name]="ok"
        except Exception:
            results[name]=traceback.format_exc()
        (WORK/"checks.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
    return int(any(v!="ok" for v in results.values()))
