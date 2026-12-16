# -*- coding: utf-8 -*-
"""运行前拦截、结果判读、参数修正、会话收尾：每条规则都用真实文件验证拦下或放行。"""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import gmt_modules_ext as ext


def _write(p: Path, text: str) -> Path:
    p.write_text(text, encoding="utf-8")
    return p


# ------------------------------------------------------------------ judge_result
@pytest.mark.parametrize("code,label", [
    (-1073741819, "0xC0000005"), (0xC0000409, "0xC0000409"), (-1073740940, "0xC0000374"),
])
def test_judge_result_names_crash_codes(code, label):
    eff, why, kind = ext.judge_result("fzblender", code, "")
    assert kind == "crash" and eff == code
    assert label in why and "崩溃" in why and "不完整" in why


def test_judge_result_exit0_with_error_is_failure():
    eff, why, kind = ext.judge_result("grdedit", 0, "grdedit [ERROR]: Could not open file ro.nc\n")
    assert (eff, kind) == (1, "stderr_error")
    assert "Could not open file ro.nc" in why
    eff, _, kind = ext.judge_result("img2grd", 0, "Error returned from GMT API: GMT_GRID_READ_ERROR (18)")
    assert (eff, kind) == (1, "stderr_error")


def test_judge_result_benign_fz_progress_is_ok():
    err = "fzanalyzer [ERROR]: Process FZ cross-profile 1\nfzblender [ERROR]: Read FZ analysis file x\n"
    assert ext.judge_result("fzanalyzer", 0, err) == (0, "", "ok")


def test_judge_result_silent_and_normal():
    eff, why, kind = ext.judge_result("sphdistance", 79, "  \n")
    assert (eff, kind) == (79, "silent") and "没有给出原因" in why
    assert ext.judge_result("grdcut", 71, "grdcut [ERROR]: bad -R") == (71, "", "ok")
    assert ext.judge_result("grdcut", 0, "grdcut [WARNING]: x") == (0, "", "ok")


# ------------------------------------------------------------------ preflight
def test_preflight_docs_topic(tmp_path):
    assert ext.preflight("docs", ["-Q", "-S", "coast"], tmp_path) == []
    assert ext.preflight("docs", ["-Q", "-S", "gmt.conf"], tmp_path) == []
    with pytest.raises(RuntimeError, match="nosuchmodule"):
        ext.preflight("docs", ["-Q", "-S", "nosuchmodule"], tmp_path)


def test_preflight_gmtvector(tmp_path):
    _write(tmp_path / "v.txt", "1 0 0\n")
    _write(tmp_path / "z.txt", "1 0 0\n0 0 0\n")
    assert ext.preflight("gmtvector", ["v.txt", "-Ci", "-Tp90"], tmp_path) == []
    for op in ("a", "d", "D", "s", "x"):
        with pytest.raises(RuntimeError, match="0xC0000409"):
            ext.preflight("gmtvector", ["v.txt", f"-T{op}"], tmp_path)
    with pytest.raises(RuntimeError, match="第 2 行是零向量"):
        ext.preflight("gmtvector", ["z.txt", "-Ci"], tmp_path)
    assert ext.preflight("gmtvector", ["z.txt", "-Ci", "-Co"], tmp_path) == []


def test_preflight_point_counts_and_collinear(tmp_path):
    _write(tmp_path / "dup.txt", "150 20\n150 20\n160 20\n")
    _write(tmp_path / "line.txt", "0 0\n1 1\n2 2\n3 3\n")
    _write(tmp_path / "ok.txt", "0 0\n10 0\n0 10\n10 10\n")
    for name in ("sphdistance", "sphinterpolate", "sphtriangulate", "triangulate"):
        with pytest.raises(RuntimeError, match="当前只有 2 个"):
            ext.preflight(name, ["dup.txt"], tmp_path)
    with pytest.raises(RuntimeError, match="共线"):
        ext.preflight("triangulate", ["line.txt"], tmp_path)
    assert ext.preflight("triangulate", ["ok.txt"], tmp_path) == []
    with pytest.raises(RuntimeError, match="欠定"):
        ext.preflight("trend2d", ["line.txt", "-Fxyz", "-N3"], tmp_path)
    assert ext.preflight("trend2d", ["line.txt", "-Fxyz", "-N2"], tmp_path) == []
    _write(tmp_path / "one.txt", "5 5\n5 5\n")
    with pytest.raises(RuntimeError, match="只有 1 个"):
        ext.preflight("fitcircle", ["one.txt", "-L2"], tmp_path)


def test_preflight_value_ranges(tmp_path):
    with pytest.raises(RuntimeError, match="不能为负"):
        ext.preflight("gmtflexure", ["-E-5k"], tmp_path)
    assert ext.preflight("grdflexure", ["-E10k"], tmp_path) == []
    with pytest.raises(RuntimeError, match="0 到 1"):
        ext.preflight("surface", ["-T1.5"], tmp_path)
    assert ext.preflight("surface", ["-Ti0.25"], tmp_path) == []
    _write(tmp_path / "pr.txt", "0 0 -1000 -2000 100 100\n")
    with pytest.raises(RuntimeError, match="z_lo=-1000"):
        ext.preflight("gravprisms", ["pr.txt"], tmp_path)
    assert ext.preflight("gravprisms", ["pr.txt", "-C+wp.txt"], tmp_path) == []
    notes = ext.preflight("grdredpol", ["-C10/5"], tmp_path)
    assert len(notes) == 1 and "低纬度" in notes[0]
    assert ext.preflight("grdredpol", ["-C10/60"], tmp_path) == []


def test_preflight_sac_and_segy(tmp_path):
    good = bytearray(632)
    good[304:308] = struct.pack("<i", 6)
    (tmp_path / "ok.sac").write_bytes(bytes(good))
    (tmp_path / "bad.sac").write_bytes(bytes(632))
    assert ext.preflight("sac", ["ok.sac", "-JX5c"], tmp_path) == []
    with pytest.raises(RuntimeError, match="bad.sac"):
        ext.preflight("sac", ["bad.sac"], tmp_path)

    head = bytearray(3600)
    head[3220:3222] = struct.pack(">H", 10)
    head[3224:3226] = struct.pack(">H", 5)
    trace = bytearray(240)
    trace[114:116] = struct.pack(">H", 10)
    full = bytes(head) + (bytes(trace) + bytes(40)) * 2
    (tmp_path / "ok.segy").write_bytes(full)
    (tmp_path / "cut.segy").write_bytes(full[:-12])
    assert ext.preflight("segy", ["ok.segy"], tmp_path) == []
    with pytest.raises(RuntimeError, match="第 2 道只有部分采样"):
        ext.preflight("segy2grd", ["cut.segy"], tmp_path)


def test_preflight_subplot_panel_range(tmp_path):
    user = tmp_path / "user"
    sdir = user / "sessions" / "gmt_session.t1"
    sdir.mkdir(parents=True)
    _write(sdir / "gmt.subplot.1", "# header\n0 0 0 1 2 5 5\n")
    env = {"GMT_SESSION_NAME": "t1", "GMT_USERDIR": str(user)}
    assert ext.preflight("subplot", ["set", "1"], tmp_path, env=env) == []
    assert ext.preflight("subplot", ["set", "0,1"], tmp_path, env=env) == []
    with pytest.raises(RuntimeError, match="1×2"):
        ext.preflight("subplot", ["set", "5"], tmp_path, env=env)
    with pytest.raises(RuntimeError, match="越界"):
        ext.preflight("subplot", ["set", "1,0"], tmp_path, env=env)


# ------------------------------------------------------------------ finalize_args / 会话
def test_finalize_docs_always_online(tmp_path):
    assert ext.finalize_args("docs", ["coast", "-Q"], tmp_path, "j") == ["-Q", "-S", "coast"]
    assert ext.finalize_args("docs", ["coast"], tmp_path, "j") == ["-S", "coast"]
    assert ext.finalize_args("docs", ["-S", "-Q", "coast"], tmp_path, "j") == ["-Q", "-S", "coast"]


def test_finalize_gmt2kml_escapes_xml(tmp_path):
    src = _write(tmp_path / "pts.txt", "> 站 A&B <1>\n150 20 a&amp;b\n")
    out = ext.finalize_args("gmt2kml", [str(src), "-Fs"], tmp_path, "job7")
    dest = Path(out[0])
    assert dest.name == "job7_xmlsafe_pts.txt" and out[1] == "-Fs"
    assert dest.read_text(encoding="utf-8") == "> 站 A&amp;B &lt;1&gt;\n150 20 a&amp;b\n"
    assert src.read_text(encoding="utf-8").startswith("> 站 A&B")
    plain = _write(tmp_path / "plain.txt", "150 20\n")
    assert ext.finalize_args("gmt2kml", [str(plain)], tmp_path, "job8") == [str(plain)]
    assert ext.finalize_args("gmt2kml", [str(src)], tmp_path, "preview") == [str(src)]


def test_abandon_session_removes_dir_without_running_gmt(tmp_path):
    user = tmp_path / "user"
    sdir = user / "sessions" / "gmt_session.ab1"
    sdir.mkdir(parents=True)
    _write(sdir / "gmt.history", "x")
    env = {"GMT_SESSION_NAME": "ab1", "GMT_USERDIR": str(user)}
    assert ext.session_dir(env) == sdir
    ext.abandon_session(str(tmp_path / "no_such_gmt.exe"), tmp_path, env)
    assert not sdir.exists()
    assert ext.session_dir({}) is None


def test_axis_units_stay_with_their_axes():
    args = ["-Bxaf+l深度", "-DJBC", "-By+lm"]
    assert ext.split_frame_args(args) == args
    assert ext.split_frame_args(["-Bxaf+l距离+t剖面", "-Byaf+u米"]) == [
        "-Bxaf+l距离", "-Byaf+u米", "-B+t剖面"]


def test_nested_begin_does_not_replace_an_active_session(tmp_path):
    env = {"GMT_USERDIR": str(tmp_path), "GMT_SESSION_NAME":"first"}
    folder = ext.session_dir(env)
    folder.mkdir(parents=True)
    marker = _write(folder / "gmt.session", "figA png")
    with pytest.raises(RuntimeError, match="已有绘图会话"):
        ext.preflight("begin", ["figB", "png"], tmp_path, env=env)
    assert marker.read_text().strip() == "figA png"
