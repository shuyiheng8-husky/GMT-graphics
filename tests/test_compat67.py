from pathlib import Path
import pytest
import compat67
import gmt_semantics as sem
import gmt_modules_ext as ext
ROOT=Path(__file__).resolve().parents[1]

def test_magnetic_options():
    assert {r["flag"] for r in sem.views("mlconverter")}==set("ASTGV")
    fields=dict(table_path=str(ROOT/"sample/chrons.gmt"),opt_T="c",opt_A_on="1")
    args,_=ext.build_module_command(sem.module("mlconverter"),fields,{},ROOT,"test")
    actual,out,note=compat67.plan("mlconverter",args,ROOT)
    assert not actual and "GSFML" in note
    assert [float(r.split()[2]) for r in out.splitlines()]==[0.78,1.95]
    assert "C2n" in out
    assert "0.781" in compat67.ml_table([args[0],"-To","-G"],ROOT)[0]

def test_unknown_and_strict(tmp_path):
    s=(ROOT/"sample/chrons.gmt").read_text().replace("C2n","UNKNOWNn").replace("C1n","c1n")
    (tmp_path/"a").write_text(s)
    assert compat67.ml_table(["a","-S"],tmp_path)[0].count("NaN")==2
    assert compat67.ml_table(["a"],tmp_path)[0].count("NaN")==1
    with pytest.raises(RuntimeError):
        compat67.plan("mlconverter",["a","-A","-G"],tmp_path)

def test_merge_replaces_only_named_pair(tmp_path):
    original="# head\n> a b 1\n1 2\n> a c 1\n3 4\n"
    (tmp_path/"a").write_text(original)
    (tmp_path/"b").write_text("> a b 2\n5 6\n7 8\n")
    assert compat67.merge(["-Aa","-Mb"],tmp_path)[0]==original.replace("a b 1\n1 2","a b 2\n5 6\n7 8")
    assert (tmp_path/"a").read_text()==original

def test_fz_temporary_copy(tmp_path):
    p=tmp_path/"az_analysis.txt"
    raw=(ROOT/"packaging/census_fixtures/fzan_analysis.txt").read_bytes()
    p.write_bytes(raw)
    args=["-Taz","-Sd","-Fg100"]
    cmd,_,note=compat67.plan("fzblender",args,tmp_path)
    assert note and cmd[0]=="filter1d"
    compat67.finish("fzblender",args,cmd,tmp_path,1)
    assert p.read_bytes()==raw and list(tmp_path.iterdir())==[p]

def test_two_station_grid(tmp_path):
    (tmp_path/"stations").write_text("150 20\n160 20\n")
    args=["stations","-I1","-R140/170/10/30","-Lk","-Gd.nc"]
    ext.preflight("sphdistance",args,tmp_path)
    assert compat67.plan("sphdistance",args,tmp_path)[0][-4:]==["SDIST","MIN","=","d.nc"]

def test_loaded_fields_match_command():
    from desktop_app import FlowNode
    node=FlowNode("meca",0,0,dict(opt_J="M12c",opt_R="112.5/115.5/29/31"))
    assert node.fields["region_w"]=="112.5" and node.fields["proj_code"]=="M"
    assert ext._assemble_friendly("meca",node.fields)["opt_J"]=="M12c"
    with pytest.raises(ValueError):
        ext._assemble_friendly("meca",dict(node.fields,region_s=""))
    raw=FlowNode("plot",0,0,dict(opt_J="X12c/-5c",opt_R="g"))
    assert not raw.fields.get("proj_code") and not raw.fields.get("region_w")
    disabled=FlowNode("plot",0,0,dict(opt_J="M12c",opt_J_on="0"))
    assert not disabled.fields.get("proj_code")

def test_context_sensitive_help():
    assert "美洲" in sem.param_help("coast","N")["fill"]
    assert "cn" in sem.param_help("x2sys_list","F")["fill"]
    assert "像元" in sem.param_help("blockmean","r")["zh"]
    assert "投影" not in sem.param_help("surface","J").get("title","") or not sem.param_help("surface","J").get("picks")
    assert "输入" in sem.param_help("plot","b")["title"]

def test_crossover_port_reaches_argv(tmp_path):
    source=tmp_path/"crossings.txt"
    source.write_text("8 sa sb\n")
    for module in ("x2sys_list","x2sys_solve"):
        mod=sem.module(module)
        fields=ext._apply_ports(mod,{},[{"from":"src","from_port":"table","to_port":"infile"}],
                 {"src":{"table":str(source)}},{"src":{"module":"x2sys_cross"}})
        args,_=ext.build_module_command(mod,fields,{},tmp_path,"cross")
        assert args.count(str(source))==1


def test_context_examples_and_units():
    assert "输出" in sem.param_help("coast","d")["title"]
    assert sem.param_help("coast","d")["example"]=="-do-9999+c2"
    assert sem.param_help("meca","d")["example"]=="-di-9999+c2"
    assert "0.5p,black" in sem.param_help("plot","W")["example"]
    assert "M12c" in sem.param_help("basemap","J")["fill"]
    assert "0.004" in sem.param_help("segy2grd","I")["fill"]
    for e in sem.help_data()["params"].values():
        assert " … " not in e["example"]
        assert "默认）。" not in e["unset"]
