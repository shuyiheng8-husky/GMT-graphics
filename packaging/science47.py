# -*- coding: utf-8 -*-
"""科研流程 A–E：用软件自己的工作流引擎（run_workflow，与画布“运行”同一条路径）搭建并运行，
再用捆绑 GMT 的原生命令独立重算，逐项比对。每个流程保存可重开的 .gmtflow.json 工程。

用法：python packaging/science47.py [A B C D E]
输出：work/science47/science47.json、科研流程实测结果.csv、各流程目录下的工程、图件、原生对照。
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "packaging"))

import gmt_modules_ext as ext  # noqa: E402
import server  # noqa: E402
from census316 import argv_to_fields, make_mgd77  # noqa: E402

OUT = ROOT / "work" / "science47"
SAMPLE = ROOT / "sample"
GRID = SAMPLE / "sample_grid_wpac.grd"
WIDE = SAMPLE / "wpac_120_160_10m.grd"
XYZ = SAMPLE / "sample_xyz_wpac.txt"
GMT = server.GMT
MODS = {m["name"]: m for m in server.MODULE_CATALOG["modules"]}
RESULTS: list[dict] = []


def ctx(cancel: threading.Event | None = None) -> dict:
    c = {
        "GMT": server.GMT, "gmt_env": server.gmt_env, "ROOT": server.ROOT,
        "OUTPUT": server.OUTPUT, "UPLOADS": server.UPLOADS, "WORK": server.WORK,
        "Log": server.Log, "run_gmt": server.run_gmt, "catalog": server.MODULE_CATALOG,
        "PIPELINE": server.PIPELINE,
    }
    if cancel is not None:
        c["cancel"] = cancel
    return c


def check(flow: str, item: str, ok: bool, detail: str, evidence: str = "") -> bool:
    RESULTS.append({"flow": flow, "item": item, "status": "通过" if ok else "失败", "detail": detail,
                    "evidence": evidence})
    print(f"[{flow}] {'通过' if ok else '失败'}  {item}：{detail}", flush=True)
    return ok


def gmt(args: list, cwd: Path, stdin: str | None = None, env_extra: dict | None = None) -> subprocess.CompletedProcess:
    env = server.gmt_env()
    env.update(env_extra or {})
    return subprocess.run([GMT] + [str(a) for a in args], cwd=str(cwd), input=stdin, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=env, timeout=600)


def node(nid: str, module: str, argv: str | list = "", x: int = 0, y: int = 0, **extra) -> dict:
    toks = shlex.split(argv, posix=False) if isinstance(argv, str) else list(argv)
    fields = argv_to_fields(MODS[module], toks)
    fields.update(extra)
    return {"id": nid, "module": module, "x": x, "y": y, "fields": fields}


def edge(a: str, b: str, fp: str, tp: str) -> dict:
    return {"id": f"{a}_{b}_{tp}", "from": a, "to": b, "from_port": fp, "to_port": tp,
            "kind": "layer" if fp == "layer" else "data"}


def spec(name: str, nodes: list, edges: list, dpi: int = 120) -> dict:
    return {"version": 2, "name": name, "dpi": dpi, "nodes": nodes, "edges": edges}


def run(sp: dict, c: dict | None = None) -> dict:
    res = ext.run_workflow(c or ctx(), json.loads(json.dumps(sp)))
    if not res.get("ok"):
        print("   工作流失败：", res.get("error"), flush=True)
    return res


def save_project(sp: dict, folder: Path) -> Path:
    p = folder / f"{sp['name']}.gmtflow.json"
    p.write_text(json.dumps(sp, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


ASCII_IO = ROOT / "work" / "science47" / "ascii_io"


def gitbash_to_win(p: str) -> str:
    m = re.match(r"^/([a-zA-Z])/(.*)$", p)
    return f"{m.group(1).upper()}:/{m.group(2)}" if m else p


def gmt_readable(path) -> Path:
    """原生 GMT 打不开中文路径；核对时先由 Python 复制到 ASCII 目录，不改动原文件。"""
    path = Path(path)
    if str(path).isascii():
        return path
    ASCII_IO.mkdir(parents=True, exist_ok=True)
    dst = ASCII_IO / ("g" + hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:10] + path.suffix)
    shutil.copy2(path, dst)
    return dst


def grdinfo(path) -> dict:
    p = gmt(["grdinfo", "-C", str(gmt_readable(path))], OUT)
    parts = p.stdout.split("\t")
    nums = [float(v) for v in parts[1:13]]
    return {"w": nums[0], "e": nums[1], "s": nums[2], "n": nums[3], "zmin": nums[4], "zmax": nums[5],
            "dx": nums[6], "dy": nums[7], "nx": int(nums[8]), "ny": int(nums[9]), "reg": int(nums[10])}


def grid_values(path) -> np.ndarray:
    p = gmt(["grd2xyz", str(gmt_readable(path)), "-Z"], OUT)
    return np.array([float(v) for v in p.stdout.split()])


def table(path_or_text, ncol: int | None = None) -> np.ndarray:
    text = Path(path_or_text).read_text("utf-8", "replace") if isinstance(path_or_text, Path) else path_or_text
    rows = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s[0] in "#>":
            continue
        try:
            rows.append([float(v) for v in s.split()[:ncol]])
        except ValueError:
            continue
    return np.array(rows)


def png(path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB")).astype(float)


def _can_inflate(blob: bytes) -> bool:
    import zlib
    try:
        zlib.decompress(blob)
        return True
    except zlib.error:
        return False


def pdf_pages(path: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page[^s]", path.read_bytes()))


def fig(res: dict, i: int = 0) -> dict:
    figs = res.get("figures") or []
    return figs[i]["paths"] if len(figs) > i else {}


def colored_columns(img: np.ndarray) -> float:
    """地图区域内有颜色（非白非黑非灰）的列占比，用来发现半幅空白。"""
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    sat = (np.max(img, axis=2) - np.min(img, axis=2)) > 30
    cols = sat.any(axis=0)
    xs = np.where(cols)[0]
    if xs.size == 0:
        return 0.0
    span = cols[xs[0]:xs[-1] + 1]
    return float(span.mean())


# ------------------------------------------------------------------ A 西太平洋
def flow_a() -> None:
    F = "A"
    d = OUT / "A"
    d.mkdir(parents=True, exist_ok=True)
    nodes = [
        node("cut", "grdcut", [str(GRID), "-R148/162/14/26"], 0, 0),
        node("grad", "grdgradient", "-A315 -Nt", 240, -80),
        node("cpt", "makecpt", "-Cgeo -T-8000/0/500", 240, 120),
        node("img", "grdimage", "-JM12c -Baf -BWSne", 480, 0),
        node("coast", "coast", "-W0.5p,black -Df", 720, 0),
        node("bar", "colorbar", ["-DJRM+o0.6c/0+w6c/0.4c", "-Baf+lm"], 960, 0),
    ]
    edges = [
        edge("cut", "grad", "grid", "grid"), edge("cut", "img", "grid", "grid"),
        edge("grad", "img", "intensity", "intensity"), edge("cpt", "img", "cpt", "cpt"),
        edge("img", "coast", "layer", "layer"), edge("coast", "bar", "layer", "layer"),
        edge("cpt", "bar", "cpt", "cpt"),
    ]
    sp = spec("A_西太平洋", nodes, edges, 120)
    save_project(sp, d)
    res = run(sp)
    if not check(F, "工作流运行", res.get("ok"), res.get("error") or f"{len(res['figures'])} 张图，用时 {res['elapsed']} s"):
        return
    cut = Path(res["products"]["cut"])
    info = grdinfo(cut)
    vals = grid_values(cut)
    check(F, "grdcut 行列与值数", (info["nx"], info["ny"], vals.size) == (85, 73, 6205),
          f"{info['nx']} 列 × {info['ny']} 行，{vals.size} 个值（期望 85×73=6205）", str(cut))
    check(F, "grdcut 极值", abs(info["zmin"] + 7558) < 1 and abs(info["zmax"] + 1363) < 1,
          f"{info['zmin']:.1f} 至 {info['zmax']:.1f} m（期望约 −7558 至 −1363）")
    nat = d / "native"
    nat.mkdir(exist_ok=True)
    gmt(["grdcut", GRID, "-R148/162/14/26", "-Gcut.nc"], nat)
    nvals = grid_values(nat / "cut.nc")
    check(F, "grdcut 与原生逐点一致", nvals.size == vals.size and float(np.nanmax(np.abs(nvals - vals))) == 0.0,
          f"原生 grdcut 同区域 {nvals.size} 个值，最大差 {float(np.nanmax(np.abs(nvals - vals))):g} m", str(nat / "cut.nc"))

    # 原生整图：同一组命令手写，不经软件
    gmt(["grdgradient", "cut.nc", "-A315", "-Nt", "-Gint.nc"], nat)
    script = [["begin", "native_A", "png,pdf", "E120"], ["makecpt", "-Cgeo", "-T-8000/0/500"],
              ["grdimage", "cut.nc", "-Iint.nc", "-JM12c", "-Baf", "-BWSne", "-R148/162/14/26"],
              ["coast", "-W0.5p,black", "-Df"], ["colorbar", "-DJRM+o0.6c/0+w6c/0.4c", "-Baf+lm"], ["end"]]
    env = {"GMT_SESSION_NAME": "sciA"}
    for cmd in script:
        gmt(cmd, nat, env_extra=env)
    app_png, nat_png = png(fig(res)["png"]), png(nat / "native_A.png")
    same = app_png.shape == nat_png.shape
    diff = float((np.abs(app_png - nat_png).max(axis=2) > 24).mean()) if same else 1.0
    check(F, "成图与原生命令对照", same and diff < 0.01,
          f"软件 {app_png.shape[1]}×{app_png.shape[0]}，原生 {nat_png.shape[1]}×{nat_png.shape[0]}，差异像素 {diff:.3%}",
          fig(res)["png"])

    # 阴影开关只改变明暗：色相基本不变，亮度改变
    sp_flat = spec("A_无阴影", nodes, [e for e in edges if e["to_port"] != "intensity"], 120)
    flat = run(sp_flat)
    a, b = png(fig(res)["png"]), png(fig(flat)["png"])
    import colorsys  # noqa: F401
    ha = np.asarray(Image.open(fig(res)["png"]).convert("HSV")).astype(float)
    hb = np.asarray(Image.open(fig(flat)["png"]).convert("HSV")).astype(float)
    mask = (ha[..., 1] > 60) & (hb[..., 1] > 60)
    dh = np.abs(ha[..., 0] - hb[..., 0])
    dh = np.minimum(dh, 255 - dh)[mask]
    dv = np.abs(ha[..., 2] - hb[..., 2])[mask]
    check(F, "阴影开关只改变强度", a.shape == b.shape and np.median(dh) <= 3 and dv.mean() > 5,
          f"彩色像素 {int(mask.sum())} 个：色相差中位数 {np.median(dh):.1f}/255，亮度差均值 {dv.mean():.1f}/255",
          fig(flat)["png"])

    # 换色标后对比两次 120 dpi
    nodes_t = json.loads(json.dumps(nodes))
    next(n for n in nodes_t if n["id"] == "cpt")["fields"]["opt_C"] = "turbo"
    turbo = run(spec("A_换色标", nodes_t, edges, 120))
    t_img = png(fig(turbo)["png"])
    changed = float((np.abs(t_img - a).max(axis=2) > 24).mean()) if t_img.shape == a.shape else 1.0
    check(F, "换色标后图面改变", t_img.shape == a.shape and changed > 0.2,
          f"geo → turbo，同尺寸 {a.shape[1]}×{a.shape[0]}，变化像素 {changed:.1%}", fig(turbo)["png"])

    # 正式出图 150/300 dpi 与 PDF
    r150, r300 = run(spec("A_150dpi", nodes, edges, 150)), run(spec("A_300dpi", nodes, edges, 300))
    s150, s300 = Image.open(fig(r150)["png"]).size, Image.open(fig(r300)["png"]).size
    check(F, "150/300 dpi 尺寸", abs(s300[0] / s150[0] - 2) < 0.02 and abs(s300[1] / s150[1] - 2) < 0.02,
          f"150 dpi {s150[0]}×{s150[1]}，300 dpi {s300[0]}×{s300[1]}，比值 {s300[0] / s150[0]:.3f}")
    pdf = Path(fig(r300)["pdf"])
    check(F, "PDF 有效且一页", pdf.read_bytes()[:5] == b"%PDF-" and pdf_pages(pdf) == 1,
          f"{pdf.name} {pdf.stat().st_size} 字节，{pdf_pages(pdf)} 页", str(pdf))
    for src, tag in ((r150, "150"), (r300, "300")):
        for k in ("png", "pdf"):
            shutil.copy2(fig(src)[k], d / f"A_{tag}dpi.{k}")

    # 宽域模板：wpac_120_160_10m.grd 单独一条
    winfo = grdinfo(WIDE)
    wn = [node("img", "grdimage", [str(WIDE), "-JM15c", "-Baf", "-Cgeo"], 0, 0),
          node("coast", "coast", "-W0.4p -Dl", 240, 0), node("bar", "colorbar", "-DJBC -Baf", 480, 0)]
    we = [edge("img", "coast", "layer", "layer"), edge("coast", "bar", "layer", "layer")]
    wsp = spec("A_宽域模板", wn, we, 120)
    save_project(wsp, d)
    wres = run(wsp)
    argv = wres.get("node_detail", {}).get("img", {}).get("argv", "")
    want_r = f"-R{winfo['w']:g}/{winfo['e']:g}/{winfo['s']:g}/{winfo['n']:g}"
    ok = wres.get("ok") and str(WIDE).replace("\\", "/").split("/")[-1] in argv.replace("\\", "/") and \
        "sample_grid_wpac" not in argv
    cols = colored_columns(png(fig(wres)["png"])) if wres.get("ok") else 0
    check(F, "宽域模板只用 wpac_120_160_10m.grd", bool(ok) and cols > 0.95,
          f"网格范围 {want_r}，{winfo['nx']}×{winfo['ny']}；命令：{argv[:160]}；彩色列覆盖 {cols:.1%}",
          fig(wres).get("png", ""))
    if wres.get("ok"):
        shutil.copy2(fig(wres)["png"], d / "A_宽域模板.png")
    shutil.copy2(fig(res)["png"], d / "A_120dpi.png")
    shutil.copy2(nat / "native_A.png", d / "A_原生对照.png")


# ------------------------------------------------------------------ B 测线采样
def flow_b() -> None:
    F = "B"
    d = OUT / "B"
    d.mkdir(parents=True, exist_ok=True)
    nodes = [node("prj", "project", "-C150/20 -E160/25 -G10 -Q", 0, 0),
             node("trk", "grdtrack", ["-G" + str(GRID)], 240, 0)]
    sp = spec("B_测线采样", nodes, [edge("prj", "trk", "table", "table")])
    save_project(sp, d)
    res = run(sp)
    if not check(F, "project → grdtrack 运行", res.get("ok"), res.get("error") or "完成"):
        return
    app = table(Path(res["products"]["trk"]))
    p = gmt(["project", "-C150/20", "-E160/25", "-G10", "-Q"], d)
    (d / "native_project.txt").write_text(p.stdout, encoding="utf-8")
    t = gmt(["grdtrack", "native_project.txt", f"-G{GRID}"], d)
    (d / "native_track.txt").write_text(t.stdout, encoding="utf-8")
    nat = table(t.stdout)
    check(F, "行数与原生一致", app.shape == nat.shape, f"软件 {app.shape[0]} 行 × {app.shape[1]} 列，原生 {nat.shape[0]} 行 × {nat.shape[1]} 列")
    if app.shape == nat.shape:
        check(F, "首末点", np.allclose(app[0, :2], [150, 20]) and np.allclose(app[-1, :2], nat[-1, :2]),
              f"首点 ({app[0, 0]:g}, {app[0, 1]:g})，末点 ({app[-1, 0]:.5f}, {app[-1, 1]:.5f})，末点距离 {app[-1, 2]:.3f} km")
        steps = np.diff(app[:, 2])
        check(F, "点距 10 km", np.allclose(steps[:-1], 10, atol=1e-6) and 0 < steps[-1] <= 10 and abs(app[-1, 2] - nat[-1, 2]) < 1e-9,
              f"前 {len(steps) - 1} 段均为 10 km，最后一段 {steps[-1]:.3f} km 落在终点 160/25 上（与原生相同）")
        md = np.nanmax(np.abs(app - nat), axis=0)
        check(F, "逐列采样值与原生一致", float(md.max()) < 1e-6,
              "各列最大差 " + " / ".join(f"{v:g}" for v in md), str(res["products"]["trk"]))

    pts = d / "三点.txt"
    pts.write_text("145 15\n155 22\n160 12\n", encoding="utf-8")
    sp3 = spec("B_三点", [node("trk", "grdtrack", "", table_path=str(pts), infile_path=str(GRID))], [])
    save_project(sp3, d)
    r3 = run(sp3)
    v3 = table(Path(r3["products"]["trk"]))[:, -1] if r3.get("ok") else np.array([])
    n3 = table(gmt(["grdtrack", pts.name, f"-G{GRID}"], d).stdout)[:, -1]
    want = np.array([-2770, -5541, -5108])
    check(F, "三点控制值", v3.size == 3 and np.all(np.abs(v3 - want) < 1) and np.allclose(v3, n3),
          f"软件 {', '.join(f'{v:.1f}' for v in v3)}；原生 {', '.join(f'{v:.1f}' for v in n3)}；期望约 −2770、−5541、−5108 m")

    # 两网格顺序：两个网格节点连到 grdtrack，输出列跟连线顺序走
    two_nodes = [node("g1", "grdcut", [str(GRID), "-R145/160/12/22"], 0, 0),
                 node("g2", "grdcut", [str(WIDE), "-R145/160/12/22"], 0, 160),
                 node("trk", "grdtrack", "", 240, 80, table_path=str(pts))]
    e1, e2 = edge("g1", "trk", "grid", "grid"), edge("g2", "trk", "grid", "grid")
    e1["id"], e2["id"] = "g1_trk", "g2_trk"
    sp_ab = spec("B_两网格", two_nodes, [e1, e2])
    save_project(sp_ab, d)
    r_ab = run(sp_ab)
    r_ba = run(spec("B_两网格换序", two_nodes, [e2, e1]))
    if r_ab.get("ok") and r_ba.get("ok"):
        ab, ba = table(Path(r_ab["products"]["trk"])), table(Path(r_ba["products"]["trk"]))
        gmt(["grdcut", GRID, "-R145/160/12/22", "-Gn1.nc"], d)
        gmt(["grdcut", WIDE, "-R145/160/12/22", "-Gn2.nc"], d)
        nab = table(gmt(["grdtrack", pts.name, "-Gn1.nc", "-Gn2.nc"], d).stdout)
        ok = ab.shape == (3, 4) and np.allclose(ab, nab) and np.allclose(ab[:, 2], ba[:, 3]) and np.allclose(ab[:, 3], ba[:, 2])
        check(F, "两网格顺序变化", ok, f"顺序 A,B 第 3/4 列 = {ab[0, 2]:.1f}/{ab[0, 3]:.1f}；换序后 = {ba[0, 2]:.1f}/{ba[0, 3]:.1f}；与原生一致 {np.allclose(ab, nab)}")
    else:
        check(F, "两网格顺序变化", False, (r_ab.get("error") or "") + " | " + (r_ba.get("error") or ""))

    # 文件与上游切换：同一批点经文件或经上游节点进入 grdtrack，结果相同
    nodes_up = [node("src", "gmtconvert", [str(pts)], 0, 0), node("trk", "grdtrack", "", 240, 0, infile_path=str(GRID))]
    r_up = run(spec("B_上游输入", nodes_up, [edge("src", "trk", "table", "table")]))
    if r_up.get("ok"):
        up = table(Path(r_up["products"]["trk"]))[:, -1]
        check(F, "文件与上游切换", up.shape == v3.shape and np.allclose(up, v3), f"上游 gmtconvert 接入：{', '.join(f'{v:.1f}' for v in up)}；直接文件：{', '.join(f'{v:.1f}' for v in v3)}")
    else:
        check(F, "文件与上游切换", False, r_up.get("error") or "")

    # 界外点
    outp = d / "界外.txt"
    outp.write_text("145 15\n100 0\n155 22\n", encoding="utf-8")
    r_o = run(spec("B_界外", [node("trk", "grdtrack", "", table_path=str(outp), infile_path=str(GRID))], []))
    n_o = table(gmt(["grdtrack", outp.name, f"-G{GRID}"], d).stdout)
    if r_o.get("ok"):
        o = table(Path(r_o["products"]["trk"]))
        check(F, "界外点", o.shape == n_o.shape and np.allclose(o, n_o, equal_nan=True) and not np.any(o[:, 0] == 100),
              f"输入 3 点含 (100,0)；软件输出 {o.shape[0]} 行，原生 {n_o.shape[0]} 行，界外点被剔除")
    else:
        check(F, "界外点", False, r_o.get("error") or "")


# ------------------------------------------------------------------ C 散点成网格
def flow_c() -> None:
    F = "C"
    d = OUT / "C"
    d.mkdir(parents=True, exist_ok=True)
    R = "-R148/162/14/26"
    nodes = [
        node("bm", "blockmedian", [str(XYZ), R, "-I10m"], 0, 0),
        node("sf", "surface", [R, "-I10m"], 240, 0),
        node("img", "grdimage", "-JM12c -Baf -BWSne -Cgeo", 480, 0),
        node("ct", "grdcontour", "-C1000 -W0.4p,black", 720, 0),
        node("coast", "coast", "-W0.5p -Df", 960, 0),
        node("bar", "colorbar", "-DJRM+o0.6c/0 -Baf", 1200, 0),
    ]
    edges = [edge("bm", "sf", "table", "table"), edge("sf", "img", "grid", "grid"), edge("sf", "ct", "grid", "grid"),
             edge("img", "ct", "layer", "layer"), edge("ct", "coast", "layer", "layer"), edge("coast", "bar", "layer", "layer")]
    sp = spec("C_散点成网格", nodes, edges, 150)
    save_project(sp, d)
    res = run(sp)
    if not check(F, "工作流运行", res.get("ok"), res.get("error") or f"用时 {res['elapsed']} s"):
        return
    nat = d / "native"
    nat.mkdir(exist_ok=True)
    bm = gmt(["blockmedian", XYZ, R, "-I10m"], nat)
    (nat / "bm.txt").write_text(bm.stdout, encoding="utf-8")
    gmt(["surface", "bm.txt", R, "-I10m", "-Gsurf.nc"], nat)
    app_bm = table(Path(res["products"]["bm"]))
    nat_bm = table(bm.stdout)
    check(F, "blockmedian 与原生一致", app_bm.shape == nat_bm.shape and np.allclose(app_bm, nat_bm),
          f"软件 {app_bm.shape[0]} 行，原生 {nat_bm.shape[0]} 行，最大差 {float(np.max(np.abs(app_bm - nat_bm))) if app_bm.shape == nat_bm.shape else 'NA'}")
    a, n = Path(res["products"]["sf"]), nat / "surf.nc"
    ia, inn = grdinfo(a), grdinfo(n)
    check(F, "网格配准、行列、范围", all(ia[k] == inn[k] for k in ("w", "e", "s", "n", "nx", "ny", "reg", "dx", "dy")),
          f"软件 {ia['w']:g}/{ia['e']:g}/{ia['s']:g}/{ia['n']:g}，{ia['nx']}×{ia['ny']}，配准 {'像元' if ia['reg'] else '网格线'}；原生 {inn['nx']}×{inn['ny']}，配准 {'像元' if inn['reg'] else '网格线'}")
    va, vn = grid_values(a), grid_values(n)
    nan_same = va.size == vn.size and np.array_equal(np.isnan(va), np.isnan(vn))
    md = float(np.nanmax(np.abs(va - vn))) if va.size == vn.size else float("inf")
    rng = float(np.nanmax(vn) - np.nanmin(vn))
    check(F, "NaN 掩膜与数值误差", nan_same and md <= 1e-3,
          f"NaN 个数 软件 {int(np.isnan(va).sum())} / 原生 {int(np.isnan(vn).sum())}；最大绝对差 {md:g} m（数据极差 {rng:.0f} m）。"
          "容差依据：同一 GMT 6.7.0 可执行文件、同一输入与参数，结果应逐位相同；网格以 float32 存储，"
          "取 1e-3 m 作为存储舍入上限", str(a))
    check(F, "等值距 1000 m", "-C1000" in res["node_detail"]["ct"]["argv"], res["node_detail"]["ct"]["argv"][:160])
    shutil.copy2(fig(res)["png"], d / "C_散点成网格.png")

    # 多图：同一工作流两张互不相连的图，各自独立出图
    multi = nodes + [node("view", "grdview", "-JM10c -JZ3c -p135/30 -Qi100 -Cgeo -Baf", 480, 300)]
    medges = edges + [edge("sf", "view", "grid", "grid")]
    rm = run(spec("C_多图", multi, medges, 120))
    figs = rm.get("figures") or []
    ok = rm.get("ok") and len(figs) == 2 and all(Path(f["paths"]["png"]).is_file() for f in figs) and \
        Path(figs[0]["paths"]["png"]).read_bytes() != Path(figs[1]["paths"]["png"]).read_bytes()
    check(F, "grdview 与多图", bool(ok), f"{len(figs)} 张图：" + "、".join(Path(f["paths"]["png"]).name for f in figs) if figs else (rm.get("error") or ""))
    if ok:
        shutil.copy2(figs[1]["paths"]["png"], d / "C_grdview.png")

    # 矢量与风羽：东、北分量由 grdmath 从样例网格坐标算出
    u, v = d / "u.nc", d / "v.nc"
    gmt(["grdmath", "-fg", "-R150/160/15/25", "-I0.5", "X", "155", "SUB", "=", str(u)], d)
    gmt(["grdmath", "-fg", "-R150/160/15/25", "-I0.5", "Y", "20", "SUB", "=", str(v)], d)
    for mod, extra, label in (("grdvector", "-Q0.3c+e -Si5c -W1p -Gred", "grdvector 矢量"),
                              ("grdbarb", "-Q0.4c -W0.8p", "grdbarb 风羽")):
        rv = run(spec("C_" + mod, [node(mod, mod, f"{u} -R150/160/15/25 -JM10c {extra} -Baf", 0, 0, comp2_path=str(v))], []))
        pngv = Path(fig(rv)["png"]) if rv.get("ok") else None
        ink = float((png(pngv).min(axis=2) < 80).mean()) if pngv and pngv.is_file() else 0.0
        check(F, label, bool(rv.get("ok")) and ink > 0.002,
              f"{'出图' if rv.get('ok') else rv.get('error')}；深色笔画占比 {ink:.2%}", str(pngv or ""))
        if pngv and pngv.is_file():
            shutil.copy2(pngv, d / f"C_{mod}.png")

    sp_nodes = [
        node("sp", "subplot", "-Fs7c/6c -A", 0, 0, subcmd="begin 1x2"),
        node("s0", "subplot", "0", 0, 80, subcmd="set"),
        node("img", "grdimage", [str(GRID), "-R150/160/15/25", "-JM?", "-Baf", "-Cgeo"], 0, 160),
        node("s1", "subplot", "1", 0, 240, subcmd="set"),
        node("ct", "grdcontour", [str(GRID), "-R150/160/15/25", "-JM?", "-Baf", "-C1000"], 0, 320),
        node("se", "subplot", "", 0, 400, subcmd="end"),
    ]
    sp_edges = [edge("sp", "s0", "layer", "layer"), edge("s0", "img", "layer", "layer"),
                edge("img", "s1", "layer", "layer"), edge("s1", "ct", "layer", "layer"),
                edge("ct", "se", "layer", "layer")]
    rs = run(spec("C_子图", sp_nodes, sp_edges))
    if rs.get("ok"):
        im = png(fig(rs)["png"])
        left = float((im[:, : im.shape[1] // 2].min(axis=2) < 40).mean())
        right = float((im[:, im.shape[1] // 2 :].min(axis=2) < 40).mean())
        check(F, "subplot 1×2", left > 0.01 and right > 0.005,
              f"左幅成像深色占比 {left:.2%}，右幅等值线深色占比 {right:.2%}", fig(rs)["png"])
        shutil.copy2(fig(rs)["png"], d / "C_subplot.png")
    else:
        check(F, "subplot 1×2", False, rs.get("error") or "")

    ins_nodes = [
        node("img", "grdimage", [str(GRID), "-R150/160/15/25", "-JM10c", "-Baf", "-Cgeo"], 0, 0),
        node("ib", "inset", "-DjTR+w3c+o0.2c", 0, 80, subcmd="begin"),
        node("ct", "coast", "-R120/160/5/35 -JM3c -Ggray -W0.4p -B0", 0, 160),
        node("ie", "inset", "", 0, 240, subcmd="end"),
    ]
    ins_edges = [edge("img", "ib", "layer", "layer"), edge("ib", "ct", "layer", "layer"), edge("ct", "ie", "layer", "layer")]
    ri = run(spec("C_插图", ins_nodes, ins_edges))
    if ri.get("ok"):
        im = png(fig(ri)["png"])
        corner = im[: im.shape[0] // 3, -im.shape[1] // 3 :]
        framed = float((corner.min(axis=2) < 40).mean())
        check(F, "inset 右上插图", framed > 0.01, f"右上角深色框线与岸线占比 {framed:.2%}", fig(ri)["png"])
        shutil.copy2(fig(ri)["png"], d / "C_inset.png")
    else:
        check(F, "inset 右上插图", False, ri.get("error") or "")

    # batch 与 movie：工作流不收这两个模块，按模块入口实跑
    data = ROOT / "work" / "census316" / "data"
    bout = ROOT / "work" / "science47" / "C" / "batch"
    bout.mkdir(exist_ok=True)
    rb = ext.run_module(ctx(), {"module": "batch", "mainscript_path": str(data / "batch_main.bat"),
                                "extra_args": f"-Nscibt -T{data / 'batch_list.txt'}", "make_png": "0"}, {})
    jobs = sorted((ROOT / "work").glob("mod_*/scibt_0.txt"), key=lambda p: p.stat().st_mtime)
    made = sorted(jobs[-1].parent.glob("scibt_*.txt")) if jobs else []
    tails = [p.read_text("utf-8", "replace").strip().splitlines()[-1].split()[-1] for p in made if p.stat().st_size]
    check(F, "batch 三组作业", bool(rb.get("ok")) and tails == ["10", "20", "30"],
          f"{'完成' if rb.get('ok') else rb.get('error')}；{len(made)} 份结果，末值 {tails}", str(made[0].parent) if made else "")

    rm = ext.run_module(ctx(), {"module": "movie", "mainscript_path": str(data / "movie_main.bat"),
                                "extra_args": f"-Nscimv -T{data / 'movie_frames.txt'} -C6cx6cx50 -Fpng", "make_png": "0"}, {})
    frames = sorted((ROOT / "work").rglob("scimv_*.png"))
    xs = []
    for fp in frames[:3]:
        im = png(fp)
        red = (im[:, :, 0] > 150) & (im[:, :, 1] < 80) & (im[:, :, 2] < 80)
        xs.append(float(np.where(red)[1].mean()) if red.any() else -1)
    check(F, "movie 三帧短动画", bool(rm.get("ok")) and len(frames) >= 3 and xs == sorted(xs) and xs[0] >= 0 and xs[-1] > xs[0],
          f"{'完成' if rm.get('ok') else (rm.get('error') or '')[:160]}；帧 {len(frames)}，红点横坐标 {[round(x, 1) for x in xs]}",
          str(frames[0].parent) if frames else "")


# ------------------------------------------------------------------ D 航次、交叉点、跨经线
def flow_d() -> None:
    F = "D"
    d = OUT / "D"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    pts = []
    for i in range(30):
        h, m = divmod(i * 10, 60)
        lon, lat = 150 + 0.2 * i, 15 + 0.1 * i
        depth = None if i in (10, 11, 12) else 4000 + 10 * i
        mag = 35000 + 100 * math.sin(i / 3)
        faa = 20 * math.cos(i / 4)
        pts.append((h, m, lat, lon, depth, mag, faa))
    cruise = d / "SCI00001.mgd77"
    make_mgd77("SCI00001", pts, cruise)
    # mgd77list 没有名为 time 的列，时间由 year..sec 组成；-Fmgd77 输出 27 个官方字段
    sp = spec("D_航次选列", [node("lst", "mgd77list", [str(cruise), "-Fmgd77"])], [])
    save_project(sp, d)
    res = run(sp)
    out = res.get("products", {}).get("lst")
    rows = Path(out).read_text("utf-8").splitlines() if out and Path(out).is_file() else []
    nat = gmt(["mgd77list", str(cruise), "-Fmgd77"], d).stdout.splitlines()
    bad_time = gmt(["mgd77list", str(cruise), "-Flon,lat,time"], d)
    check(F, "mgd77list 选列与原生一致", res.get("ok") and len(rows) == 30 and rows == nat,
          f"软件 {len(rows)} 行，原生 {len(nat)} 行，逐行相同 {rows == nat}；{res.get('error') or ''}", str(out or ""))
    check(F, "mgd77list 列名 time 不存在", bad_time.returncode != 0 and "time" in bad_time.stderr,
          f"-Flon,lat,time 被 GMT 拒绝：{bad_time.stderr.strip().splitlines()[0][:80] if bad_time.stderr.strip() else ''}")
    if rows:
        # MGD77 顺序：drt id tz year month day hour min lat lon ptc twt depth ... mtf1 mtf2 mag ... faa
        cols = [r.split("\t") for r in rows]
        depth = [c[12] for c in cols]
        miss = [i for i, v in enumerate(depth) if v.lower() == "nan"]
        check(F, "航迹位置", cols[0][8:10] == ["15", "150"] and abs(float(cols[-1][9]) - 155.8) < 1e-6,
              f"首点 {cols[0][9]}E,{cols[0][8]}N，末点 {cols[-1][9]}E,{cols[-1][8]}N")
        stamp = lambda c: f"{c[3]}-{int(c[4]):02d}-{int(c[5]):02d} {int(c[6]):02d}:{float(c[7]):05.2f}"
        check(F, "时间", stamp(cols[0]) == "2001-01-01 00:00.00" and stamp(cols[-1]) == "2001-01-01 04:50.00",
              f"{stamp(cols[0])} 至 {stamp(cols[-1])}，10 分钟一个点")
        check(F, "缺测核查", miss == [10, 11, 12], f"水深缺测记录序号 {miss}（期望 10、11、12，写入时为 9 填充，读出为 NaN）")
        check(F, "单位：水深 m、磁 nT、重力 mGal", abs(float(depth[0]) - 4000) < 0.05 and abs(float(cols[0][15]) - 35000) < 0.05
              and abs(float(cols[0][23]) - 20) < 0.05, f"首点 水深 {depth[0]} m，总场 {cols[0][15]} nT，空间重力异常 {cols[0][23]} mGal")

    # 地磁参考场：IGRF 与 CM4 的适用年代、分量、单位
    def magref(t: str, model: str) -> tuple[int, str, str]:
        p = gmt(["mgd77magref", f"-F{model}", "-A+y"], d, stdin=f"150 15 0 {t}\n")
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    # -F? 默认列：lon lat z time F H X Y Z D I；-Fxyzhf 实际输出 X Y Z H，没有总场 F
    def comps(line: str) -> tuple[float, float, float, float, float]:
        f_, h, x, y, z = [float(v) for v in line.split()[4:9]]
        return f_, h, x, y, z

    code, igrf, err = magref("2001.0", "?/0")
    try:
        f, h, x, y, z = comps(igrf)
        ok = (abs(math.hypot(x, y) - h) < 0.01 and abs(math.sqrt(x * x + y * y + z * z) - f) < 0.01 and 20000 < f < 70000)
        det = (f"IGRF 2001 年 (150E,15N)：X {x:.1f} Y {y:.1f} Z {z:.1f} nT，H {h:.1f} nT，总场 F {f:.1f} nT；"
               f"H²=X²+Y²、F²=X²+Y²+Z² 自洽，单位 nT")
    except (ValueError, IndexError):
        ok, det = False, f"输出不可解析：{igrf[:120]} {err[:200]}"
    check(F, "mgd77magref IGRF 分量与单位", ok, det)
    code_c, cm4, err_c = magref("2001.0", "?/1")
    code_o, cm4_out, err_o = magref("2010.0", "?/1")
    try:
        fc = comps(cm4)[0]
        ok_c = 20000 < fc < 70000
    except (ValueError, IndexError):
        fc, ok_c = float("nan"), False
    bad_out = code_o != 0 or "nan" in cm4_out.lower() or "[ERROR]" in err_o or "outside" in err_o.lower() or not cm4_out
    check(F, "CM4 适用年代", ok_c and bad_out,
          f"2001 年 CM4 核场 F={fc:.0f} nT；2010 年（超出 CM4 1960–2002）：exit {code_o}，输出 “{cm4_out[:60]}”，提示 “{(err_o or '无')[:120]}”")

    # x2sys：隔离 TAG，两条已知交点的测线，再测无交点
    home = d / "x2sys_home"
    home.mkdir()
    old = os.environ.get("X2SYS_HOME")
    os.environ["X2SYS_HOME"] = str(home)
    try:
        t1, t2, t3 = d / "line1.txt", d / "line2.txt", d / "line3.txt"
        t1.write_text("".join(f"{150 + 0.1 * i:.1f} 15 100\n" for i in range(21)), encoding="utf-8")
        t2.write_text("".join(f"151 {14 + 0.1 * i:.1f} 130\n" for i in range(21)), encoding="utf-8")
        t3.write_text("".join(f"{150 + 0.1 * i:.1f} 17 90\n" for i in range(21)), encoding="utf-8")
        nodes = [node("init", "x2sys_init", "SCITAG -Dgeoz -Etxt -F -R149/153/13/18 -G -I0.1", 0, 0),
                 node("cross", "x2sys_cross", [str(t1), str(t2), "-TSCITAG", "-Qe"], 240, 0)]
        xs = spec("D_交叉点", nodes, [])
        save_project(xs, d)
        r = run(xs)
        txt = Path(r["products"]["cross"]).read_text("utf-8") if r.get("ok") and r.get("products", {}).get("cross") else ""
        rows = table(txt)
        tagdir = home / "SCITAG"
        if rows.size and rows.ndim == 2:
            x, y, dz = rows[0, 0], rows[0, 1], rows[0, -1]
            # 列：lon lat t1 t2 dist1 dist2 head1 head2 vel1 vel2 z_X z_M → 交叉差 z_X = z1 - z2
            check(F, "x2sys 交点位置与差值符号", rows.shape[0] == 1 and abs(x - 151) < 1e-6 and abs(y - 15) < 1e-6,
                  f"TAG 目录 {tagdir.name} 在隔离 X2SYS_HOME 下；1 个交点 ({x:g}, {y:g})；整行 {txt.strip().splitlines()[-1][:160]}")
            zcols = rows[0, -2:]
            check(F, "x2sys 交叉差 = 测线1 − 测线2", abs(zcols[0] - (100 - 130)) < 1e-6 and abs(zcols[1] - 115) < 1e-6,
                  f"z_X = {zcols[0]:g}（100 − 130），z_M = {zcols[1]:g}（均值 115）")
        else:
            check(F, "x2sys 交点位置与差值符号", False, (r.get("error") or "") + txt[:200])
        nat = gmt(["x2sys_cross", t1.name, t2.name, "-TSCITAG", "-Qe"], d, env_extra={"X2SYS_HOME": str(home)})
        nat_abs = gmt(["x2sys_cross", t1, t2, "-TSCITAG", "-Qe"], d, env_extra={"X2SYS_HOME": str(home)})
        check(F, "原生 x2sys_cross 读不了带盘符的路径", nat_abs.returncode != 0 and "Cannot open" in nat_abs.stderr,
              f"原生直接给 D:\\…\\line1.txt：exit {nat_abs.returncode}，{nat_abs.stderr.strip().splitlines()[-1][:90] if nat_abs.stderr.strip() else ''}；"
              "软件把测线复制到工作目录、只传文件名")
        nat_rows = table(nat.stdout)
        same = nat_rows.shape == rows.shape and bool(np.allclose(nat_rows, rows, equal_nan=True))
        check(F, "x2sys 与原生一致", same, f"原生输出 {nat_rows.shape[0]} 个交点，逐列相同（NaN 视为相同）{same}")
        none = run(spec("D_无交点", [node("cross", "x2sys_cross", [str(t1), str(t3), "-TSCITAG", "-Qe"])], []))
        ntxt = Path(none["products"]["cross"]).read_text("utf-8") if none.get("ok") and none.get("products", {}).get("cross") else ""
        check(F, "x2sys 无交点", none.get("ok") and table(ntxt).size == 0, f"两条平行测线（15N 与 17N）：交点 {table(ntxt).shape[0] if table(ntxt).size else 0} 个；{none.get('error') or ''}")
        rep = run(spec("D_报告", [node("cross", "x2sys_cross", [str(t1), str(t2), "-TSCITAG"]),
                                 node("rep", "x2sys_report", "-TSCITAG -Cz", 240, 0)],
                      [edge("cross", "rep", "out", "infile")]))
        rtxt = Path(rep["products"]["rep"]).read_text("utf-8") if rep.get("ok") and rep.get("products", {}).get("rep") else ""
        check(F, "x2sys_report 计数", rep.get("ok") and bool(re.search(r"\b1\b", rtxt)),
              (rtxt.strip().replace("\n", " | ")[:220]) or (rep.get("error") or ""))
    finally:
        if old is None:
            os.environ.pop("X2SYS_HOME", None)
        else:
            os.environ["X2SYS_HOME"] = old

    # 三种物理量剖面图，叠加示例磁条带拾取点
    prof = d / "profile.txt"
    pr = gmt(["mgd77list", str(cruise), "-Fdist,depth,faa,mtf1"], d)
    prof.write_text(pr.stdout, encoding="utf-8")
    for col, unit, label in ((1, "m", "水深"), (2, "mGal", "重力"), (3, "nT", "磁场")):
        sub = d / f"profile_{unit}.txt"
        sub.write_text("".join(f"{ln.split()[0]} {ln.split()[col]}\n" for ln in pr.stdout.splitlines()
                               if ln.strip() and ln.split()[col].lower() != "nan"), encoding="utf-8")
    picks = d / "磁条带拾取点.txt"
    picks.write_text("150.6 15.3\n152.4 16.2\n154.2 17.1\n", encoding="utf-8")
    pn = [node("trk", "mgd77track", [str(cruise), "-R149/157/14/19", "-JM12c", "-Baf", "-W1p,blue"], 0, 0),
          node("pk", "plot", [str(picks), "-Sc0.25c", "-Gred", "-W0.5p"], 240, 0),
          node("m1", "plot", [str(d / "profile_m.txt"), "-R0/700/3900/4400", "-JX12c/3c", "-Baf", "-BWSne+t水深剖面", "-By+lm", "-W1p", "-Y-5c"], 480, 0),
          node("m2", "plot", [str(d / "profile_mGal.txt"), "-R0/700/-25/25", "-JX12c/3c", "-Baf", "-BWSne", "-By+lmGal", "-W1p,darkgreen", "-Y-4.5c"], 720, 0),
          node("m3", "plot", [str(d / "profile_nT.txt"), "-R0/700/34850/35150", "-JX12c/3c", "-Baf", "-BWSne", "-By+lnT", "-W1p,red", "-Y-4.5c"], 960, 0)]
    pe = [edge("trk", "pk", "layer", "layer"), edge("pk", "m1", "layer", "layer"), edge("m1", "m2", "layer", "layer"),
          edge("m2", "m3", "layer", "layer")]
    psp = spec("D_航迹与剖面", pn, pe, 150)
    save_project(psp, d)
    rp = run(psp)
    if rp.get("ok"):
        shutil.copy2(fig(rp)["png"], d / "D_航迹与剖面.png")
    check(F, "航迹图与 m/mGal/nT 剖面", rp.get("ok") and colored_columns(png(fig(rp)["png"])) > 0.3,
          rp.get("error") or f"{Path(fig(rp)['png']).name}：航迹、3 个拾取点、水深 m、重力 mGal、磁场 nT 三条剖面", fig(rp).get("png", ""))

    # 麦哲伦区域 176°E–170°W = 176/190/2/13：0–360 与 −180–180 两种经度的网格
    gmt(["grdmath", "-R170/200/0/15", "-I0.1", "-fg", "X", "Y", "ADD", "=", "east360.nc"], d)
    gmt(["grdmath", "-R-180/180/-10/20", "-I0.25", "-fg", "X", "360", "MOD", "=", "pm180.nc"], d)
    neg = gmt(["grdcut", "east360.nc", "-R176/-170/2/13", "-Gneg.nc"], d)
    check(F, "GMT 不接受 -R176/-170 写法", neg.returncode != 0,
          f"原生 grdcut -R176/-170/2/13：exit {neg.returncode}，{(neg.stderr.strip().splitlines() or [''])[-1][:80]}；跨 180° 必须写成 176/190")
    for gname, want in (("east360.nc", (141, 111)), ("pm180.nc", (57, 45))):
        cut = run(spec(f"D_麦哲伦裁剪_{gname[:-3]}", [node("cut", "grdcut", [str(d / gname), "-R176/190/2/13"])], []))
        natp = gmt(["grdcut", gname, "-R176/190/2/13", "-Gnat_" + gname], d)
        if cut.get("ok") and natp.returncode == 0:
            ci, ni = grdinfo(cut["products"]["cut"]), grdinfo(d / ("nat_" + gname))
            cv, nv = grid_values(cut["products"]["cut"]), grid_values(d / ("nat_" + gname))
            full = abs(ci["w"] - 176) < 1e-9 and abs(ci["e"] - 190) < 1e-9 and (ci["nx"], ci["ny"]) == want
            same = cv.size == nv.size and np.allclose(cv, nv, equal_nan=True)
            check(F, f"跨经线裁剪 {gname} → 176/190/2/13", full and same and not np.isnan(cv).any(),
                  f"软件裁出 {ci['w']:g}/{ci['e']:g}/{ci['s']:g}/{ci['n']:g}，{ci['nx']}×{ci['ny']}（期望 176/190，{want[0]}×{want[1]}）；"
                  f"NaN {int(np.isnan(cv).sum())}；与原生一致 {same}" + ("" if full else "。GMT 6.7 的 grdcut 在 −180–180 网格上只取到 180，180–190 一段丢失"),
                  str(cut["products"]["cut"]))
        else:
            check(F, f"跨经线裁剪 {gname} → 176/190/2/13", False, (cut.get("error") or "") + natp.stderr[:200])
        r = run(spec(f"D_麦哲伦_{gname[:-3]}", [node("img", "grdimage", [str(d / gname), "-R176/190/2/13", "-JM12c", "-Baf", "-Cturbo"]),
                                             node("coast", "coast", "-W0.5p -Dl", 240, 0)],
                     [edge("img", "coast", "layer", "layer")]))
        if not r.get("ok"):
            check(F, f"麦哲伦 {gname} 成图无半幅空白、无接缝", False, r.get("error") or "")
            continue
        shutil.copy2(fig(r)["png"], d / f"D_麦哲伦_{gname[:-3]}.png")
        a = png(fig(r)["png"])
        cov = colored_columns(a)
        h, w = a.shape[:2]
        left, right = colored_columns(a[:, : w // 2]), colored_columns(a[:, w // 2:])
        # 接缝：176/190 图里 180° 位于 (180−176)/14 处；两侧颜色都应是数据色而不是白条
        seam_x = None
        sat = (a.max(axis=2) - a.min(axis=2)) > 30
        xs = np.where(sat.any(axis=0))[0]
        if xs.size:
            seam_x = int(xs[0] + (xs[-1] - xs[0]) * 4 / 14)
        seam_ok = seam_x is not None and sat[:, max(seam_x - 3, 0):seam_x + 4].any(axis=1).mean() > 0.5
        check(F, f"麦哲伦 {gname} 成图无半幅空白、无接缝", cov > 0.95 and left > 0.9 and right > 0.9 and bool(seam_ok),
              f"彩色列覆盖 {cov:.1%}（左半 {left:.1%}，右半 {right:.1%}）；180° 附近 ±3 列有数据色的行占 "
              f"{(sat[:, max(seam_x - 3, 0):seam_x + 4].any(axis=1).mean() if seam_x is not None else 0):.1%}", fig(r)["png"])


# ------------------------------------------------------------------ E 中文路径
def flow_e() -> None:
    F = "E"
    d = OUT / "E" / "中文 项目 目录"
    if d.parent.exists():
        shutil.rmtree(d.parent)
    d.mkdir(parents=True)
    grid = d / "带 空格 网格.nc"
    tmp_grid = OUT / "E" / "cut_ascii.nc"
    gmt(["grdcut", GRID, "-R148/162/14/26", f"-G{tmp_grid}"], OUT)
    shutil.copy2(tmp_grid, grid)  # GMT 自己写不了中文路径，文件由 Python 放到中文目录
    tmp_grid.unlink()
    cpt = d / "自定义 色标.cpt"
    cpt.write_text("-8000\t0/0/120\t-5000\t0/120/255\n-5000\t0/120/255\t-3000\t120/220/255\n"
                   "-3000\t120/220/255\t0\t255/255/200\nB\t0/0/0\nF\t255/255/255\nN\t128/128/128\n", encoding="utf-8")
    out_grid = d / "回写 结果.nc"
    nodes = [
        node("cut", "grdcut", [str(grid), "-R150/160/15/25", "-G" + str(out_grid)], 0, 0),
        node("img", "grdimage", ["-JM12c", "-Baf", "-BWSne+t西太平洋 测试图", "-C" + str(cpt)], 240, 0),
        node("bar", "colorbar", ["-DJBC", "-Baf+l水深 (m)", "-C" + str(cpt)], 480, 0),
    ]
    edges = [edge("cut", "img", "grid", "grid"), edge("img", "bar", "layer", "layer")]
    sp = spec("E_中文工程 图", nodes, edges, 150)
    proj = save_project(sp, d)
    res = run(sp)
    if not check(F, "中文路径、空格网格、自定义 CPT 运行", res.get("ok"), res.get("error") or f"工程 {proj.name}"):
        return
    pngp, pdfp = Path(fig(res)["png"]), Path(fig(res)["pdf"])
    check(F, "中文输出名", "中文工程" in pngp.name and pngp.is_file() and pdfp.is_file(), f"{pngp.name}、{pdfp.name}", str(pngp))
    vals = grid_values(out_grid) if out_grid.is_file() else np.array([])
    ref = grid_values(grid)
    nat = gmt(["grdcut", gmt_readable(grid), "-R150/160/15/25", f"-G{OUT / 'E' / 'nat_cut.nc'}"], OUT / "E")
    nv = grid_values(OUT / "E" / "nat_cut.nc")
    same = vals.size > 0 and vals.size == nv.size and bool(np.allclose(vals, nv))
    check(F, "数据回写到中文目录", out_grid.is_file() and same,
          f"{out_grid.name} {vals.size} 个值，范围 {grdinfo(out_grid)['w']:g}/{grdinfo(out_grid)['e']:g}/{grdinfo(out_grid)['s']:g}/{grdinfo(out_grid)['n']:g}；"
          f"原生 grdcut 得 {nv.size} 个值，逐点一致 {same}（源网格 {ref.size} 个值）" if same or nv.size else
          f"读取失败：回写 {vals.size} 个值，原生 exit {nat.returncode} {nat.stderr.strip()[:120]}", str(out_grid))
    # 中文标题真画出来：与不带标题的图比较标题区，PDF 内嵌中文字体
    no_title = json.loads(json.dumps(nodes))
    no_title[1]["fields"]["opt_B"] = "WSne"
    no_title[1]["fields"]["extra_args"] = no_title[1]["fields"].get("extra_args", "").replace("-BWSne+t西太平洋 测试图", "")
    bare = run(spec("E_无标题", no_title, edges, 150))
    a, b = png(pngp), png(fig(bare)["png"]) if bare.get("ok") else None
    if b is not None and a.shape == b.shape:
        band = (np.abs(a - b).max(axis=2) > 40)[: a.shape[0] // 6]
        ink = float(band.mean())
    elif b is not None:
        # 标题让画布变高，两图尺寸不同；直接数带标题图顶部区域的深色字形像素
        top = a[: a.shape[0] // 6]
        ink = float((top.max(axis=2) < 90).mean())
    else:
        ink = 0.0
    import zlib
    names = []
    for blob in [pdfp.read_bytes()] + [zlib.decompress(m) for m in re.findall(rb"stream\r?\n(.*?)endstream", pdfp.read_bytes(), re.S)
                                       if _can_inflate(m)]:
        names += [n.decode() for n in re.findall(rb"/BaseFont\s*/([^\s/>]+)", blob)]
    font = re.search(r"(YaHei|SimHei|SimSun|AppCJK)", " ".join(names))
    check(F, "中文标题真实字形", ink > 0.002 and font is not None,
          f"有无标题两图顶部 1/6 区域差异像素 {ink:.2%}；PDF 字体 {font.group(1) if font else '未找到中文字体'}", str(pngp))
    shutil.copy2(pngp, d / "E_中文工程图.png")

    # 导出完整成图脚本，搬到干净新目录逐行重跑（本机无 Bash，用同样的 gmt 命令行执行）
    script = ext.workflow_script(ctx(), sp)
    clean = OUT / "E" / "干净 新目录"
    clean.mkdir()
    (clean / "workflow.gmt").write_text(script, encoding="utf-8", newline="\n")
    stage = Path(r"C:\Users\Public\gmt_stage") / "sci_e_clean"
    if stage.exists():
        shutil.rmtree(stage)
    (stage / "job").mkdir(parents=True)
    env = {"GMT_SESSION_NAME": "sciE"}
    ran, fails, copied = 0, [], 0
    # 按脚本自身的规则执行：目录含非英文 → WORK 换成 ASCII 目录；cp 行照做；$WORK 展开
    for ln in script.splitlines():
        s = ln.strip()
        if s.startswith("cp "):
            parts = shlex.split(s.replace("$WORK", stage.as_posix()))
            src = gitbash_to_win(parts[1])
            shutil.copy2(src, parts[2])
            copied += 1
            continue
        if not s.startswith("gmt "):
            continue
        argv = [a.replace("$WORK", stage.as_posix()) for a in shlex.split(s)[1:]]
        p = gmt(argv, stage, env_extra=env)
        ran += 1
        if p.returncode != 0:
            fails.append(f"{' '.join(argv)[:80]} → {p.stderr.strip()[:120]}")
    produced = sorted(stage.glob("*.png"))
    for f in stage.glob("*.*"):
        shutil.copy2(f, clean / f.name)
    if produced:
        s_img, a_img = png(produced[0]), png(pngp)
        same = s_img.shape == a_img.shape and float((np.abs(s_img - a_img).max(axis=2) > 24).mean()) < 0.01
        pdfs = sorted(stage.glob("*.pdf"))
        pages = pdf_pages(pdfs[0]) if pdfs else 0
    else:
        same, pages = False, 0
    sv = grid_values(out_grid)
    check(F, "导出脚本在干净目录复跑", not fails and bool(produced) and same and pages == pdf_pages(pdfp),
          f"执行脚本里 {copied} 条 cp、{ran} 条 gmt 命令，失败 {len(fails)}；图 {produced[0].name if produced else '无'} 与软件图一致 {same}；PDF 页数 {pages} / {pdf_pages(pdfp)}。"
          + (" " + "；".join(fails) if fails else "") + " 本机没有 Bash 也没有可用的 WSL，脚本由核对程序按同样顺序逐行执行，bash 外壳本身未运行",
          str(clean / "workflow.gmt"))
    shutil.rmtree(stage, ignore_errors=True)

    # 失败与恢复
    miss = json.loads(json.dumps(sp))
    miss["nodes"][0]["fields"]["infile_path"] = str(d / "不存在 的网格.nc")
    rm = run(miss)
    check(F, "缺网格", not rm.get("ok") and rm["node_status"].get("cut") == "error" and "不存在" in (rm.get("error") or "")
          and "不存在 的网格.nc" in (rm.get("error") or ""),
          f"报错：{(rm.get('error') or '')[:160]}；节点状态 {rm.get('node_status')}")
    dep = spec("E_缺依赖", [node("img", "grdimage", ["-JM12c", "-Baf"])], [])
    rd = run(dep)
    check(F, "缺依赖（成像没有网格）", not rd.get("ok"), f"报错：{(rd.get('error') or '')[:160]}")
    ev = threading.Event()
    ev.set()
    rc = run(sp, ctx(ev))
    ev2 = threading.Event()
    timer = threading.Timer(0.8, ev2.set)
    timer.start()
    rc2 = run(spec("E_运行中取消", nodes + [node("big", "grdimage", [str(WIDE), "-JM20c", "-Baf", "-Cgeo", "-X25c"], 0, 300)], edges, 600), ctx(ev2))
    timer.cancel()
    after = run(sp)
    check(F, "取消后可恢复", rc.get("cancelled") and (rc2.get("cancelled") or rc2.get("ok")) and after.get("ok")
          and Path(fig(after)["png"]).read_bytes() != b"",
          f"开始前取消：{rc.get('error')}；运行中取消：{rc2.get('error') or '已在取消前完成'}；再次运行 {'成功' if after.get('ok') else '失败'}")
    old = {k: os.environ.get(k) for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY")}
    for k in old:
        os.environ[k] = "http://127.0.0.1:9"
    try:
        off = run(sp)
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    check(F, "断网（代理指向不存在的端口）", off.get("ok"), off.get("error") or "流程只读本地数据，照常出图")
    ro = Path(os.environ.get("WINDIR", r"C:\Windows")) / "System32" / "gmt_sci_test.nc"
    bad = json.loads(json.dumps(sp))
    bad["nodes"][0]["fields"]["opt_G"] = str(ro)
    rb = run(bad)
    again = run(sp)
    check(F, "目录不可写后恢复", not rb.get("ok") and again.get("ok") and not ro.exists(),
          f"写入 {ro.parent} 报错：{(rb.get('error') or '')[:140]}；改回可写目录后 {'成功' if again.get('ok') else '失败'}")


def main(argv: list[str]) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    flows = {"A": flow_a, "B": flow_b, "C": flow_c, "D": flow_d, "E": flow_e}
    pick = [a.upper() for a in argv] or list(flows)
    for k in pick:
        print(f"===== 流程 {k} =====", flush=True)
        try:
            flows[k]()
        except Exception as exc:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(k, "流程脚本异常", False, f"{type(exc).__name__}: {exc}")
    old = json.loads((OUT / "science47.json").read_text("utf-8")) if (OUT / "science47.json").is_file() else []
    keep = [r for r in old if r["flow"] not in pick]
    allr = sorted(keep + RESULTS, key=lambda r: r["flow"])
    (OUT / "science47.json").write_text(json.dumps(allr, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(OUT / "科研流程实测结果.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["flow", "item", "status", "detail", "evidence"])
        w.writeheader()
        w.writerows(allr)
    bad = [r for r in allr if r["status"] != "通过"]
    print(f"合计 {len(allr)} 项，通过 {len(allr) - len(bad)}，失败 {len(bad)}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
