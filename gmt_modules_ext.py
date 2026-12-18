#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""All-module parameter-panel runner for GMT GUI."""
from __future__ import annotations

import json
import os
import re
import shlex
import compat67
import shutil
import subprocess
import threading
import time
import uuid
from pathlib import Path

SAFE_FLAG = re.compile(r"^[A-Za-z]$")
SAFE_VAL = re.compile(r"^[\w./:+@%,\-\\ =\[\]\|]*$", re.UNICODE)


def _non_ascii(text: str) -> bool:
    return any(ord(ch) > 127 for ch in str(text))


def kill_tree(proc: subprocess.Popen) -> None:
    """连同 GMT 拉起的 gswin64c/ffmpeg 一起结束；只杀 gmt.exe 会留下孤儿进程继续占 CPU。"""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    else:
        proc.kill()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def session_dir(env: dict) -> Path | None:
    name = env.get("GMT_SESSION_NAME")
    if not name:
        return None
    user = env.get("GMT_USERDIR") or str(Path.home() / ".gmt")
    return Path(user) / "sessions" / f"gmt_session.{name}"


def abandon_session(gmt: str, cwd: Path, env: dict, timeout: int = 60) -> None:
    """出错后收掉现代模式会话，不再出图。

    直接删掉会话目录；出错时图多半是空的，走 gmt end 会卡在 Ghostscript 裁边上。
    找不到会话目录时才退回 gmt end，并在超时后连子进程一起结束。
    """
    sdir = session_dir(env)
    if sdir is not None and sdir.is_dir():
        shutil.rmtree(sdir, ignore_errors=True)
        if not sdir.exists():
            return
    proc = subprocess.Popen([gmt, "end"], cwd=str(cwd), env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        kill_tree(proc)


# ------------------------------------------------------------------ 运行前检查与结果判读
_CRASH_CODES = {
    0xC0000005: "访问越界（0xC0000005）",
    0xC0000409: "栈缓冲区检查失败（0xC0000409）",
    0xC00000FD: "栈溢出（0xC00000FD）",
    0xC0000374: "堆损坏（0xC0000374）",
}
_FATAL_MARKERS = ("[ERROR]", "Error returned from GMT API")
_BENIGN_ERRORS = re.compile(r"\[ERROR\]: (Process FZ cross-profile|Read FZ analysis file|Perform primary filtering$|Process FZ .* \[segment [0-9]+\]$|Save FZ blend results to )")


def judge_result(name: str, code: int, err: str) -> tuple[int, str, str]:
    """把 GMT 的退出码和错误输出判成 (有效退出码, 补充说明, 类别)。

    类别：ok / stderr_error（退出码 0 但输出了错误，结果不可信）/ crash / silent（非零退出且无任何说明）。
    """
    ucode = code & 0xFFFFFFFF if code < 0 and code != -9 else code
    if ucode in _CRASH_CODES:
        return code, (f"GMT {name} 程序崩溃：{_CRASH_CODES[ucode]}，没有给出任何说明。"
                      "这是捆绑 GMT 自身的缺陷；即使已生成输出文件，内容也可能不完整，请核对后再用，"
                      "或换一组参数、改用其他模块。"), "crash"
    if code < 0 or re.search(r"Caught signal number|Segmentation fault|double free|Assertion .+ failed", err or ""):
        return code or 1, f"GMT {name} 异常终止（{code}），不能使用可能残缺的产物。", "crash"
    if code == 0:
        bad = next((ln.strip() for ln in (err or "").splitlines()
                    if any(m in ln for m in _FATAL_MARKERS) and not _BENIGN_ERRORS.search(ln)), "")
        if bad:
            return 1, f"GMT {name} 退出码为 0，但输出了错误：{bad[:200]}。结果没有正确写出，按失败处理。", "stderr_error"
        return 0, "", "ok"
    if not (err or "").strip():
        return code, (f"GMT {name} 失败（退出码 {code}），没有给出原因。"
                      "常见原因：输入点太少或全部重复、文件被截断、参数组合不被支持。"), "silent"
    return code, "", "ok"


def _input_files(args: list[str], cwd: Path | None) -> list[Path]:
    out = []
    for a in args:
        a = str(a)
        if a.startswith("-") or "=" in a:
            continue
        p = Path(a)
        if not p.is_absolute() and cwd is not None:
            p = Path(cwd) / p
        if p.is_file():
            out.append(p)
    return out


def _table_rows(path: Path, ncol: int) -> list[tuple[float, ...]]:
    rows = []
    for line in path.read_text("utf-8", "replace").splitlines():
        s = line.strip()
        if not s or s[0] in "#>":
            continue
        parts = s.replace(",", " ").split()
        try:
            rows.append(tuple(float(v) for v in parts[:ncol]))
        except ValueError:
            continue
    return [r for r in rows if len(r) == ncol]


def depth_range(fields: dict) -> tuple[float,float]:
    """Read untransformed text tables only. Never guess post-transform depth columns."""
    import math
    if fields.get("src_table")=="link" or fields.get("extra_args") or any(
            _flag_active(fields,k) for k in ("i","b","e","q","h","d")):
        raise ValueError("已启用上游数据或读表选项，请按处理后的深度手动设置色带范围。")
    path=Path(fields.get("table_path") or "")
    if not path.is_file():
        raise ValueError("请先选择震源目录。")
    low,high=0.0,math.inf
    if _flag_active(fields,"D"):
        low,high=map(float,fields["opt_D"].split("/"))
    start,end=math.inf,-math.inf
    with path.open("r",encoding="utf-8-sig",errors="replace") as stream:
        for number,line in enumerate(stream,1):
            line=line.strip()
            if not line or line.startswith(("#",">")):
                continue
            try:
                depth=float(line.replace(","," ").split()[2])
            except (ValueError,IndexError):
                raise ValueError(f"第 {number} 行无法读取深度，请检查列顺序或表头。") from None
            if math.isfinite(depth) and low<=depth<=high:
                start,end=min(start,depth),max(end,depth)
    if not start<end:
        raise ValueError("需要至少两个不同的有效深度才能按范围分级。")
    return start,end


def _opt(args: list[str], flag: str) -> str | None:
    for a in args:
        a = str(a)
        if a.startswith("-" + flag):
            return a[2:]
    return None


def _lead_number(text: str | None) -> float | None:
    m = re.match(r"\s*([+-]?\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)", text or "")
    return float(m.group(1)) if m else None


def _collinear(pts: list[tuple[float, float]]) -> bool:
    if len(pts) < 3:
        return True
    x0, y0 = pts[0]
    far = max(pts, key=lambda p: (p[0] - x0) ** 2 + (p[1] - y0) ** 2)
    dx, dy = far[0] - x0, far[1] - y0
    scale = (dx * dx + dy * dy) or 1.0
    return all(abs(dx * (p[1] - y0) - dy * (p[0] - x0)) <= 1e-9 * scale for p in pts)


def _sac_header_ok(path: Path) -> bool:
    blob = path.read_bytes()[:632]
    if len(blob) < 632:
        return False
    import struct
    return any(struct.unpack(fmt, blob[304:308])[0] == 6 for fmt in ("<i", ">i"))


def _segy_problem(path: Path) -> str:
    import struct
    blob = path.read_bytes()
    if len(blob) < 3600 + 240:
        return "文件不到 3840 字节，没有完整的卷头和第一道"
    ns_bin = struct.unpack(">H", blob[3220:3222])[0]
    fmt = struct.unpack(">H", blob[3224:3226])[0]
    bps = {1: 4, 2: 4, 3: 2, 5: 4, 8: 1}.get(fmt, 4)
    pos, k = 3600, 0
    while pos < len(blob):
        if pos + 240 > len(blob):
            return f"第 {k + 1} 道的道头不完整，文件被截断"
        ns = struct.unpack(">H", blob[pos + 114:pos + 116])[0] or ns_bin
        pos += 240 + ns * bps
        k += 1
        if pos > len(blob):
            return f"第 {k} 道只有部分采样（应 {ns} 个），文件被截断"
    return ""


_DOC_TOPICS = {"gmt", "gmt.conf", "cookbook", "tutorial", "gallery", "api", "settings", "defaults",
               "anim", "animations", "changes", "proj-codes", "colorbar", "cpt", "modern", "classic"}
_MODULE_NAMES: set[str] = set()


def _app_roots() -> list[Path]:
    import sys
    roots = [Path(__file__).resolve().parent]
    if getattr(sys, "frozen", False):
        roots.insert(0, Path(sys.executable).resolve().parent)
    return roots


def _module_names() -> set[str]:
    if not _MODULE_NAMES:
        for root in _app_roots():
            try:
                _MODULE_NAMES.update(m["name"] for m in load_catalog(root).get("modules", []))
            except (OSError, ValueError, KeyError):
                continue
            if _MODULE_NAMES:
                break
    return _MODULE_NAMES


def preflight(name: str, args: list[str], cwd: Path | None = None, gmt: str | None = None,
              env: dict | None = None) -> list[str]:
    """运行前拦下 GMT 会默默算错、崩溃或卡死的输入。返回提示列表；不能运行时抛出 RuntimeError。"""
    args = [str(a) for a in args]
    files = _input_files(args, cwd)
    notes: list[str] = []

    if name == "mgd77sniffer" and gmt:
        for token in args:
            if token.startswith("-"):
                continue
            path = Path(token)
            if not path.is_absolute() and cwd:
                path = Path(cwd) / path
            if not path.is_file() and re.fullmatch(r"[a-zA-Z0-9_-]+", token):
                located = subprocess.run([gmt,"mgd77path",token],cwd=cwd,env=env,
                    capture_output=True,timeout=20,text=True,errors="replace")
                if not located.returncode and located.stdout.strip():
                    path = Path(located.stdout.strip().splitlines()[0])
            if path.is_file() and path.suffix.lower()==".mgd77":
                with path.open("rb") as stream:
                    for _ in range(24):
                        stream.readline()
                    count = sum(1 for _ in range(3) if stream.readline().strip())
                if count < 3:
                    raise RuntimeError(f"{path.name} 只有 {count} 条航迹记录，不能可靠进行三点异常检查。请提供更长的航迹。")

    if name == "begin" and env:
        active = session_dir(env)
        if active and (active / "gmt.session").is_file():
            raise RuntimeError("已有绘图会话，先用 end 结束当前图组，或用 figure 新增图件。")
    if name in ("grdfft", "grdvs30") and gmt and not any(a.startswith("-R") for a in args):
        for grid in files:
            if grid.suffix.lower() not in {".nc", ".grd"}:
                continue
            info = subprocess.run([gmt, "grdinfo", str(grid), "-Cn", "-M"], cwd=cwd, env=env,
                                  capture_output=True, timeout=90, text=True, errors="replace")
            for line in info.stdout.splitlines():
                columns = line.split()
                if info.returncode == 0 and len(columns) == 17 and columns[14].isdigit() and int(columns[14]):
                    if name == "grdvs30":
                        raise RuntimeError(f"{grid.name} 有 {columns[14]} 个 NaN。缺测地形可能被误算成有效 Vs30，请先裁出有效区域或完成缺测处理。")
                    raise RuntimeError(f"{grid.name} 有 {columns[14]} 个 NaN。请先检查缺测范围并补齐，不能直接做傅里叶变换。")
    if files and not any(a.startswith(("-bi", "-i", "-h", "-:")) for a in args):
        if name in {"mask", "fzanalyzer"} and not any(f.stat().st_size for f in files):
            raise RuntimeError(f"{name} 的输入文件为空，请提供有效记录。")
        if len(files) == 1 and files[0].suffix.lower() in {".txt", ".xyz", ".csv", ".tsv"}:
            if name == "contour" and not any(a.startswith("-E") for a in args):
                points = sorted(set(_table_rows(files[0], 2)))
                if len(points) < 3 or _collinear(points):
                    raise RuntimeError("contour 需要至少三个不共线的有效点才能构建三角网。")
            if name in ("meca", "coupe") and any(a.startswith("-Sa") for a in args) and "-Fo" not in args:
                if not _table_rows(files[0], 7):
                    raise RuntimeError(f"{name} -Sa 需要 X、Y、深度、走向、倾角、滑动角和震级七列。")
            if name == "ternary" and not any(sum(r) != 0 for r in _table_rows(files[0], 3)):
                raise RuntimeError("ternary 没有可归一化的记录，三个分量的和不能为零。")
    if name == "x2sys_solve" and files and not files[0].stat().st_size:
        raise RuntimeError("交叉点表为空，无法求解测线改正量。")

    if name == "docs":
        topic = next((a for a in args if not a.startswith("-")), "")
        if topic and topic.lower() not in _DOC_TOPICS and topic not in _module_names():
            raise RuntimeError(f"没有名为“{topic}”的 GMT 模块或文档页。请填写模块名（如 coast）或 "
                               "gmt.conf、cookbook、tutorial、gallery、api 之一。")

    if name == "subplot" and args[:1] == ["set"] and env:
        sdir = session_dir(env)
        layouts = sorted(sdir.glob("gmt.subplot.*"), key=lambda p: p.stat().st_mtime) if sdir and sdir.is_dir() else []
        target = next((a for a in args[1:] if not a.startswith("-")), None)
        if layouts and target:
            row = next((ln.split() for ln in layouts[-1].read_text("utf-8", "replace").splitlines()
                        if ln.strip() and not ln.startswith("#")), [])
            nrow, ncol = (int(row[3]), int(row[4])) if len(row) > 4 else (0, 0)
            try:
                parts = [int(v) for v in target.split(",")]
            except ValueError:
                parts = []
            bad = (len(parts) == 1 and not 0 <= parts[0] < nrow * ncol) or \
                  (len(parts) == 2 and not (0 <= parts[0] < nrow and 0 <= parts[1] < ncol))
            if nrow and bad:
                raise RuntimeError(f"当前子图布局是 {nrow}×{ncol}，面板编号从 0 起，最大为 {nrow * ncol - 1}"
                                   f"（或行,列 不超过 {nrow - 1},{ncol - 1}），所选面板 {target} 越界。")

    if name == "gmtvector":
        op = _opt(args, "T")
        if op and op[:1] in "aDdsx":
            raise RuntimeError(f"捆绑的 GMT 6.7.0 在做 gmtvector 两向量运算（-T{op[:1]}）时会直接崩溃（0xC0000409），"
                               "得不到结果。可改用 -Tp（大圆极点）、-Tr（旋转）、-Tt（平移）或不加 -T 做坐标换算。")
        if "-Ci" in args and "-Co" not in args:
            for f in files:
                for i, r in enumerate(_table_rows(f, 3), 1):
                    if r == (0.0, 0.0, 0.0):
                        raise RuntimeError(f"{f.name} 第 {i} 行是零向量，没有方向，无法换算成经纬度"
                                           "（GMT 会输出 0/0 这个假位置）。")

    if name in ("gmtflexure", "grdflexure"):
        te = _lead_number(_opt(args, "E"))
        if te is not None and te < 0:
            raise RuntimeError(f"{name} 的弹性厚度 -E 不能为负（当前 {te:g}）。请填写 0 或正数，例如 -E10k。")

    if name == "fitcircle" and files:
        n = len(set(_table_rows(files[0], 2)))
        if n < 2:
            raise RuntimeError(f"fitcircle 至少需要 2 个不同的点才能拟合大圆或小圆，当前只有 {n} 个。")

    if name in ("sphdistance", "sphinterpolate", "sphtriangulate", "triangulate") and files:
        pts = sorted(set(_table_rows(files[0], 2)))
        if name == "sphdistance" and len(pts) == 2:
            try:
                supported = compat67.two_sites([str(a) for a in args],Path(cwd or "."))
            except (OSError,ValueError) as exc:
                raise RuntimeError(str(exc)) from exc
            if not supported:
                raise RuntimeError("当前只有 2 个不重合的站点。请同时填写 -R、-I 和 -G，以 -Lk 计算千米距离。")
        elif len(pts) < 3:
            raise RuntimeError(f"{name} 至少需要 3 个不重合的点，当前只有 {len(pts)} 个（重复点只算一次）。")
        if name == "triangulate" and _collinear(pts):
            raise RuntimeError("triangulate 的输入点全部共线，无法组成三角形。")

    if name == "trend2d" and files:
        n_model = int(_lead_number(_opt(args, "N")) or 0)
        pts = sorted(set(_table_rows(files[0], 2)))
        if n_model >= 3 and _collinear(pts):
            raise RuntimeError(f"trend2d -N{n_model} 需要 x、y 两个方向的变化，但输入点全部共线，平面趋势欠定。")

    if name == "gravprisms" and files and _opt(args, "C") is None:
        for i, r in enumerate(_table_rows(files[0], 4), 1):
            if r[2] > r[3]:
                raise RuntimeError(f"gravprisms 第 {i} 个棱柱的底 z_lo={r[2]:g} 高于顶 z_hi={r[3]:g}。"
                                   "格式是 x y z_lo z_hi …，请交换这两列。")

    if name == "sac":
        for f in files:
            if not _sac_header_ok(f):
                raise RuntimeError(f"{f.name} 没有有效的 632 字节 SAC 头段（版本号不是 6），不是 SAC 文件或已损坏。")

    if name in ("segy", "segyz", "segy2grd"):
        for f in files:
            if f.suffix.lower() in (".segy", ".sgy", ".seg"):
                why = _segy_problem(f)
                if why:
                    raise RuntimeError(f"{f.name}：{why}。GMT 读到这里会直接退出且不说明原因。")

    if name == "surface":
        t = _opt(args, "T")
        if t is not None:
            v = _lead_number(t.lstrip("bi"))
            if v is not None and not 0 <= v <= 1:
                raise RuntimeError(f"surface 张力 -T 必须在 0 到 1 之间，当前 {v:g}。")

    if name == "grdredpol":
        c = _opt(args, "C")
        if c and "/" in c:
            dip = _lead_number(c.split("/")[1])
            if dip is not None and abs(dip) < 15:
                notes.append(f"倾角 {dip:g}° 接近赤道，化极在低纬度很不稳定，结果会放大南北向噪声，请谨慎解释。")

    if name == "grdgravmag3d" and gmt:
        grids = [f for f in files if f.suffix.lower() in (".nc", ".grd")]
        if len(grids) >= 2:
            infos = []
            for g in grids[:2]:
                p = subprocess.run([gmt, "grdinfo", "-C", str(g)], capture_output=True, text=True, env=env,
                                   timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                infos.append(p.stdout.split()[1:5] + p.stdout.split()[7:11])
            if infos[0] != infos[1]:
                raise RuntimeError("grdgravmag3d 的顶、底两个界面网格范围或间距不同，GMT 会按错位的节点计算。"
                                   "请先用 grdsample 把两张网格重采样到同一范围和间距。")
    return notes


def _xml_escape_file(src: Path, dest: Path) -> bool:
    text = src.read_text("utf-8", "replace")
    if not any(ch in text for ch in "&<>"):
        return False
    lines = []
    for line in text.splitlines():
        head, body = (">", line[1:]) if line.startswith(">") else ("", line)
        body = re.sub(r"&(?!(?:amp|lt|gt|quot|apos|#\d+);)", "&amp;", body)
        lines.append(head + body.replace("<", "&lt;").replace(">", "&gt;"))
    dest.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return True


def finalize_args(name: str, args: list[str], uploads: Path, job: str) -> list[str]:
    """模块特有的参数修正，界面上无法表达或 GMT 有已知问题的地方。"""
    if name == "docs":
        # 捆绑 GMT 的本地文档地址写死为编译机路径 c:/programs/gmt6/...，并不存在，只能用 -S 在线页
        lead = [f for f in ("-Q", "-S") if f in args or f == "-S"]
        args = lead + [a for a in args if a not in ("-Q", "-S")]
    if name == "gmt2kml" and job != "preview":
        for i, a in enumerate(args):
            p = Path(str(a))
            if not str(a).startswith("-") and p.is_file():
                dest = Path(uploads) / f"{job}_xmlsafe_{p.name}"
                if _xml_escape_file(p, dest):
                    args[i] = str(dest)
                break
    return args


# 中文字形：GMT 6.7 自带的 PostScript 字体没有汉字，Ghostscript 也找不到 “Microsoft YaHei”。
# 做法：在 ASCII 的中转目录里放 PSL_custom_fonts.txt（GMT_USERDIR 读它）和 Ghostscript 的 cidfmap，
# 把字体名 AppCJK 指到系统里的中文字体文件；文字按系统代码页 GBK 编码交给 GMT（stage_call 已这样编码），
# 所以用 GBK-EUC-H。
CJK_FONT = "AppCJK--GBK-EUC-H"
_CJK_DONE: dict[str, str] = {}


def _cjk_font_file() -> Path | None:
    cands: list[Path] = []
    if os.name == "nt":
        wf = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        cands += [wf / n for n in ("msyh.ttc", "simhei.ttf", "simsun.ttc")]
    for root in _app_roots():
        cands.append(root / "fonts" / "NotoSansCJKsc-Regular.ttf")
    cands += [Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
              Path("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc")]
    return next((c for c in cands if c.is_file()), None)


def cjk_env() -> dict[str, str]:
    """返回画中文所需的 GMT_USERDIR / GS_LIB；找不到中文字体时返回空字典。"""
    if "ready" in _CJK_DONE:
        return {k: v for k, v in _CJK_DONE.items() if k != "ready"}
    custom = os.environ.get("GMT_APP_CJK_FONT")
    font = Path(custom) if custom else (_cjk_font_file() if os.name == "nt" else None)
    if font and not font.is_file():
        font = None
    if font is None:
        _CJK_DONE["ready"] = ""
        return {}
    try:
        base = _stage_root()
    except RuntimeError:
        _CJK_DONE["ready"] = ""
        return {}
    home, gs = base / "gmt_home", base / "gs_font"
    home.mkdir(parents=True, exist_ok=True)
    gs.mkdir(parents=True, exist_ok=True)
    if _non_ascii(str(font)):
        local = gs / ("AppCJK" + font.suffix)
        if not local.is_file() or local.stat().st_size != font.stat().st_size:
            shutil.copy2(font, local)
        font = local
    fonts_txt = "AppCJK--GBK-EUC-H\t0.700\t1\nAppCJK--UniGB-UTF8-H\t0.700\t1\n"
    if not (home / "PSL_custom_fonts.txt").is_file() or (home / "PSL_custom_fonts.txt").read_text("ascii", "replace") != fonts_txt:
        (home / "PSL_custom_fonts.txt").write_text(fonts_txt, encoding="ascii")
    sub = "/SubfontID 0 " if font.suffix.lower() == ".ttc" else ""
    cid = f"/AppCJK << /FileType /TrueType /Path ({font.as_posix()}) {sub}/CSI [(GB1) 5] >> ;\n"
    if not (gs / "cidfmap").is_file() or (gs / "cidfmap").read_text("ascii", "replace") != cid:
        (gs / "cidfmap").write_text(cid, encoding="ascii")
    dirs = [str(gs)]
    cmap = Path("/usr/share/poppler/cMap/Adobe-GB1")
    if os.name != "nt" and cmap.is_dir():
        resources = gs / "Resource"
        resources.mkdir(exist_ok=True)
        if not (resources / "CMap").exists():
            (resources / "CMap").symlink_to(cmap, target_is_directory=True)
        dirs.append(str(resources))
    _CJK_DONE.update(ready="1", GMT_USERDIR=str(home), GS_LIB=os.pathsep.join(dirs))
    return {"GMT_USERDIR": str(home), "GS_LIB": os.pathsep.join(dirs)}


def apply_cjk_env(env: dict) -> dict:
    """把中文字体目录并进 GMT 环境；调用方自己设过 GMT_USERDIR 的不改。"""
    fonts = cjk_env()
    if not fonts:
        return env
    env.setdefault("GMT_USERDIR", fonts["GMT_USERDIR"])
    old = env.get("GS_LIB", "")
    if fonts["GS_LIB"] not in old.split(os.pathsep):
        env["GS_LIB"] = fonts["GS_LIB"] + (os.pathsep + old if old else "")
    return env


def cjk_font_args() -> list[str]:
    f = CJK_FONT if os.name == "nt" else "AppCJK--UniGB-UTF8-H"
    # 刻度字体不动：中文字体里没有 GMT 画度符号用的环形字形，换了会变成乱码
    return ["set", "FONT_TITLE", f"16p,{f},black", "FONT_LABEL", f"12p,{f},black"]


def _stage_root() -> Path:
    if os.name != "nt":
        import tempfile
        return Path(tempfile.gettempdir()) / f"gmt_stage_{os.getuid()}"
    for cand in (Path(r"C:\Users\Public\gmt_stage"), Path(r"C:\gmt_stage")):
        if not _non_ascii(str(cand)):
            cand.mkdir(parents=True, exist_ok=True)
            return cand
    raise RuntimeError("找不到纯 ASCII 的临时目录，GMT 无法直接打开中文路径")


_OUTPUT_FLAGS = ("-G", "-D", "-A", "-F", "-T", "-W", "-M", "-N", "-S")

_PATH_SUFFIXES = (
    ".grd", ".nc", ".cpt", ".txt", ".dat", ".tsv", ".csv", ".xyz",
    ".png", ".pdf", ".jpg", ".jpeg", ".tif", ".tiff", ".gif",
)


def _looks_like_path(text: str) -> bool:
    """路径里有分隔符或文件后缀。-Baf+t标题 这种修饰不是路径。"""
    if any(sep in text for sep in ("/", "\\")) or (len(text) > 2 and text[1] == ":"):
        return True
    head = text.split("+", 1)[0]
    return head.lower().endswith(_PATH_SUFFIXES)


def classify_token(token: str) -> str:
    """text 原样保留。infile 是已有文件。outfile 是要写出的路径。"""
    token = str(token)
    if len(token) > 2 and token[0] == "-" and token[1].isalpha():
        body = token[2:]
        if Path(body).is_file():
            return "infile"
        if _looks_like_path(body):
            return "missing"
        return "text"
    if Path(token).is_file():
        return "infile"
    if _looks_like_path(token):
        return "missing"
    return "text"


def _drive_path(token: str) -> bool:
    body = token[2:] if len(token) > 2 and token[0] == "-" and token[1].isalpha() else token
    return Path(body).is_absolute() or bool(re.match(r"^[A-Za-z]:[\\/]", body))


def _nocolon_path(token: str, cwd: Path) -> str:
    """x2sys 把文件名里的 ':' 当成时间列分隔符，D:\\… 这种路径会被截断，改成相对路径。"""
    prefix = ""
    body = token
    if len(token) > 2 and token[0] == "-" and token[1].isalpha() and re.match(r"^[A-Za-z]:[\\/]", token[2:]):
        prefix, body = token[:2], token[2:]
    p = Path(body)
    cwd = Path(cwd)
    if p.is_file():
        # 相对路径里的 ../ 也会让 x2sys 找不到测线，只认当前目录下的文件名
        dest = cwd / p.name
        if p.resolve() != dest.resolve():
            cwd.mkdir(parents=True, exist_ok=True)
            if dest.exists() and dest.read_bytes() != p.read_bytes():
                dest = cwd / f"x2_{uuid.uuid4().hex[:6]}_{p.name}"
            shutil.copy2(p, dest)
        return prefix + dest.name
    if p.is_absolute() and p.parent.resolve() == cwd.resolve():
        return prefix + p.name
    return token


def stage_call(args: list[str], cwd: Path, module: str = "") -> tuple[list[str], Path, dict]:
    """中文路径先复制到 ASCII 目录再交给 GMT，并记下用户原来的文件。

    args 可以带模块名（run_gmt），也可以只有参数（run_module 传 module）。"""
    cwd = Path(cwd)
    tokens = [str(a) for a in args]
    module = module or (tokens[0] if tokens else "")
    first_is_arg = bool(module) and bool(tokens) and tokens[0] != module
    colon_fix = module.startswith("x2sys_") and any(_drive_path(t) for t in (tokens if first_is_arg else tokens[1:]))
    interesting = _non_ascii(str(cwd)) or any(_non_ascii(t) for t in tokens) or colon_fix
    if not interesting:
        return tokens, cwd, {}
    stage = _stage_root() / ("s" + uuid.uuid4().hex[:10])
    stage.mkdir(parents=True, exist_ok=True)
    mapping: dict[str, str] = {}
    n = 0

    def copy_in(raw: str) -> str:
        nonlocal n
        src = Path(raw)
        if not src.is_file():
            return raw
        n += 1
        dest = stage / f"in{n}{src.suffix.lower() or '.dat'}"
        shutil.copy2(src, dest)
        mapping[str(dest)] = str(src.resolve())
        return str(dest)

    def park_out(raw: str) -> str:
        nonlocal n
        src = Path(raw)
        n += 1
        dest = stage / f"out{n}{src.suffix.lower() or '.dat'}"
        mapping[str(dest)] = str(src)
        return str(dest)

    new_args = []
    for k, token in enumerate(tokens):
        if colon_fix and (k > 0 or first_is_arg) and _drive_path(token):
            new_args.append(_nocolon_path(token, cwd))
            continue
        kind = classify_token(token)
        # 还不存在的中文输出路径（如 -G结果.nc）也要先写到 ASCII 目录，结束后再拷回
        if _non_ascii(token) and ((kind == "missing" and token[:2] in _OUTPUT_FLAGS)
                                  or (module in _GRID_WRITERS and token.startswith("-G"))):
            new_args.append(token[:2] + park_out(token[2:]))
            continue
        if kind in ("text", "missing") or not _non_ascii(token):
            new_args.append(token)
            continue
        if len(token) > 2 and token[0] == "-" and token[1].isalpha():
            body = token[2:]
            new_args.append(token[:2] + (copy_in(body) if kind == "infile" else park_out(body)))
            continue
        new_args.append(copy_in(token) if kind == "infile" else park_out(token))
    work = cwd
    if _non_ascii(str(cwd)):
        work = stage
    (stage / "path_map.txt").write_text(
        "\n".join(f"{k}\t{v}" for k, v in mapping.items()) + f"\n# cwd\t{cwd}\n",
        encoding="utf-8",
    )
    return new_args, work, {"stage": str(stage), "cwd": str(cwd), "map": mapping}


def stage_finish(info: dict) -> None:
    if not info:
        return
    stage = Path(info["stage"])
    orig = Path(info["cwd"])
    orig.mkdir(parents=True, exist_ok=True)
    for src, dest in (info.get("map") or {}).items():
        sp, dp = Path(src), Path(dest)
        if sp.is_file() and sp.name.startswith("out"):
            dp.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, dp)
    if str(stage) != str(orig):
        for item in stage.iterdir():
            if item.is_file() and not item.name.startswith("in") and item.name != "path_map.txt":
                shutil.copy2(item, orig / item.name)
    (orig / "path_map.txt").write_text(Path(stage, "path_map.txt").read_text(encoding="utf-8"), encoding="utf-8")


def require_input_files(module: str, args: list[str]) -> None:
    """输入文件不存在时先用中文说明，免得只看到 GMT 的英文报错。"""
    for tok in [str(a) for a in args]:
        flag = tok[:2] if len(tok) > 2 and tok[0] == "-" and tok[1].isalpha() else ""
        raw = tok[2:] if flag else tok
        if not flag and tok.startswith("-"):
            continue
        # 150/160/15/25 这类范围也带斜杠，只有写成 Windows 路径或带文件后缀的才当文件查
        if flag in _OUTPUT_FLAGS or not ("\\" in raw or (len(raw) > 2 and raw[1] == ":")
                                         or raw.split("+", 1)[0].lower().endswith(_PATH_SUFFIXES)):
            continue
        if not Path(raw).exists():
            raise RuntimeError(f"{module} 找不到输入文件：{raw}（文件不存在，请检查路径）")


def tokenize(val: str) -> list[str]:
    """按引号切参数。保留 Windows 反斜杠，不用 shell。"""
    val = (val or "").strip()
    if not val:
        return []
    try:
        toks = shlex.split(val, posix=False)
    except ValueError as exc:
        raise RuntimeError(f"参数引号不完整: {exc}") from exc
    # -B 的标题、轴标签可以带空格（-BWSne+t西太平洋 测试图），空格后面的词仍属于这个参数
    out: list[str] = []
    for tok in toks:
        prev = out[-1] if out else ""
        if (prev.startswith("-B") and re.search(r"\+[tLlpsSu]", prev) and not tok.startswith("-")
                and not prev.endswith(('"', "'"))):
            out[-1] = prev + " " + tok
            continue
        out.append(tok)
    return out


def load_catalog(root: Path) -> dict:
    p = root / "module_catalog.json"
    if not p.exists():
        return {"modules": [], "groups": [], "module_count": 0}
    from param_guide import attach_magnetic
    return attach_magnetic(json.loads(p.read_text(encoding="utf-8")))


def module_by_name(catalog: dict, name: str) -> dict | None:
    for m in catalog.get("modules", []):
        if m["name"] == name:
            return m
    return None


def _flag_active(fields: dict, flag: str) -> bool:
    """关掉的开关不算。没写开关时，只有非空文字才算打开。"""
    raw = fields.get(f"opt_{flag}_on")
    val = (fields.get(f"opt_{flag}") or "").strip()
    if raw is None or str(raw) == "":
        return bool(val)
    if str(raw).lower() not in ("1", "true", "on", "yes"):
        return False
    return bool(val)


def project_geometry(fields: dict) -> bool:
    """端点模式要 -C 和 -E。方位模式要 -C、-A 和 -L。关掉的旧文字不参与。"""
    if _flag_active(fields, "C") and _flag_active(fields, "E"):
        return True
    if _flag_active(fields, "C") and _flag_active(fields, "A") and _flag_active(fields, "L"):
        return True
    return False


def project_can_generate(fields: dict) -> bool:
    """无表生成测线还必须有点距 -G，否则 GMT 会去等标准输入。"""
    return project_geometry(fields) and _flag_active(fields, "G")


def _resolve_multi_grids(fields: dict, linked: list) -> list[str]:
    """grdtrack 的多张网格。当前选择是文件就只用文件，是连线就只用连线，顺序跟连线一致。"""
    choice = (fields.get("src_grid") or "").strip()
    explicit = (fields.get("infile_path") or "").strip()
    linked = [str(p).strip() for p in linked if str(p).strip()]
    if choice == "file":
        return [explicit] if explicit else []
    if choice == "link":
        return linked
    if explicit and linked:
        raise RuntimeError("grdtrack 同时有网格文件和上游连线，请在参数里选择用哪一个")
    if linked:
        return linked
    return [explicit] if explicit else []


_FRAME_MODS = ("+t", "+g", "+b", "+n", "+o", "+w", "+x", "+y", "+z", "+i")


def split_frame_args(args: list[str]) -> list[str]:
    """显式指定 x、y、z 轴时，保留每根轴的标签与单位。
    - 单独的 -B+tX 与 -BWSne 同时出现时报错，-B+lX 则可以；
    - -BWSne+tX 合法，但 -BWSne+lX（只有轴标签、没有标题）报错。
    所以标题 +t 等边框修饰符放到边框 -B 上；轴标签 +l、单位 +u 等放到第一个间隔 -B 上，没有就用 -Bp。"""
    frame_letters = set("WSENZwsenzlrbtu")
    items = [str(a) for a in args]
    frame_mods, axis_mods = "", ""
    parsed: list[str | None] = []

    def split_mods(text: str) -> None:
        nonlocal frame_mods, axis_mods
        for m in re.findall(r"\+[^+]*", text):
            if m[1:2] in ("l", "L", "p", "s", "S", "u"):
                axis_mods += m
            else:
                frame_mods += m

    for s in items:
        if s.startswith("-B") and len(s) > 2 and "+" in s:
            body = s[2:]
            cut = body.find("+")
            head = body[:cut]
            if re.match(r"^[ps]?[xyz]", head):
                own = []
                for modifier in re.findall(r"\+[^+]*", body[cut:]):
                    if modifier[1:2] in ("l", "L", "p", "s", "S", "u"):
                        own.append(modifier)
                    else:
                        frame_mods += modifier
                parsed.append("-B" + head + "".join(own))
                continue
            split_mods(body[cut:])
            # 纯边框字母的 -B 先原样保留，最后再挂边框修饰符
            parsed.append("-B" + head if head else None)
            continue
        parsed.append(s)
    if not frame_mods and not axis_mods:
        return items
    if frame_mods:
        idx = next((i for i, s in enumerate(parsed) if s and s.startswith("-B") and len(s) > 2
                    and set(s[2:]) <= frame_letters), None)
        if idx is None:
            parsed.append("-B" + frame_mods)
        else:
            parsed[idx] = parsed[idx] + frame_mods
    if axis_mods:
        idx = next((i for i, s in enumerate(parsed) if s and s.startswith("-B") and len(s) > 2
                    and not set(s[2:].split("+")[0]) <= frame_letters), None)
        if idx is None:
            parsed.append("-Bp" + axis_mods)
        else:
            parsed[idx] = parsed[idx] + axis_mods
    return [s for s in parsed if s is not None]


def build_module_command(mod: dict, fields: dict, files: dict, uploads: Path, job: str) -> tuple[list[str], dict]:
    """Return argv after module name, and meta."""
    args: list[str] = []
    meta = {"saved_uploads": []}

    # positionals / files
    for pos in mod.get("positionals", []):
        pid = pos["id"]
        if pid in ("infile", "table") or pos.get("type") == "file":
            # Several table-producing modules use "infile" in GMT's catalog.
            # The visual table port, including its upstream connection, stores table_path.
            if pid=="infile" and mod["name"] in _TABLE_PRODUCTS and fields.get("table_path"):
                fields=dict(fields,infile_path=fields["table_path"])
            upload_key = pid  # form field name for file
            path = (fields.get(pid + "_path") or fields.get(pid) or "").strip().strip('"')
            if upload_key in files and files[upload_key][1]:
                fname, payload = files[upload_key]
                dest = uploads / f"{job}_{pid}_{Path(fname).name}"
                dest.write_bytes(payload)
                path = str(dest)
                meta["saved_uploads"].append(path)
            required = bool(pos.get("required"))
            if mod.get("name") == "makecpt" and pid == "table":
                required = False
            if mod.get("name") == "grdtrack" and pid == "infile":
                required = False
                if path and not fields.get("_grids"):
                    fields["_grids"] = _resolve_multi_grids(fields, [])
                path = ""
            if mod.get("name") == "project" and pid in ("table", "infile"):
                if project_can_generate(fields) and not path:
                    required = False
                elif not path and project_geometry(fields):
                    raise RuntimeError(
                        "project 没有输入表，要生成测线还缺点距 -G（例如 10 表示每 10 km 一个点）。"
                        "请打开 -G 并填写点距，或接入一张要投影的点表。"
                    )
                elif not path:
                    raise RuntimeError(
                        "project 还不能生成测线。端点模式请填写并打开中心 -C 和终点 -E；"
                        "方位模式请填写并打开中心 -C、方位 -A 和长度 -L。也可以接入一张输入表。"
                        "关掉的开关里残留的旧文字不会算数。"
                    )
            if path:
                args.append(path)
            elif required:
                raise RuntimeError(f"模块 {mod['name']} 需要：{pos['label']}")
        elif pos.get("type") == "text":
            val = (fields.get(pid) or "").strip()
            if val:
                args.extend(tokenize(val))
            elif pos.get("required") and mod.get("name") != "makecpt":
                raise RuntimeError(f"模块 {mod['name']} 需要：{pos['label']}")

    # options from schema: field opt_X_enable / opt_X
    for opt in mod.get("options", []):
        fl = opt.get("flag") or ""
        if not fl or not SAFE_FLAG.match(fl):
            continue
        on_key = f"opt_{fl}_on"
        on_raw = fields.get(on_key, None)
        val = (fields.get(f"opt_{fl}") or "").strip()
        # 显式关闭优先。只有旧工程没写开关时，才把非空值当成打开。
        if on_raw is None or str(on_raw) == "":
            enabled = bool(val)
        else:
            enabled = str(on_raw).lower() in ("1", "true", "on", "yes")
        if not enabled:
            continue
        import gmt_semantics
        from param_guide import problem
        warning = problem(gmt_semantics.param_help(mod["name"], fl) or {}, val)
        if warning:
            raise RuntimeError(f"{mod['name']} -{fl} · {warning}")
        if opt.get("type") == "checkbox":
            args.append(f"-{fl}")
        elif val == "":
            args.append(f"-{fl}")
        else:
            if not SAFE_VAL.match(val) and not Path(val).exists():
                # allow existing paths even with spaces via quoting later; reject shell metacharacters
                if any(ch in val for ch in ";&|<>`$"):
                    raise RuntimeError(f"-{fl} 参数含非法字符")
            args.append(f"-{fl}{val}")

    # shortcuts for R/J if not already
    flags_present = {a[1] for a in args if a.startswith("-") and len(a) > 1}
    region = (fields.get("region_R") or "").strip()
    proj = (fields.get("proj_J") or "").strip()
    if region and "R" not in flags_present:
        args.append(f"-R{region}")
    if proj and "J" not in flags_present:
        args.append(f"-J{proj}")

    extra = (fields.get("extra_args") or "").strip()
    if extra:
        if any(ch in extra for ch in ";&|<>`$"):
            raise RuntimeError("额外参数含非法 shell 字符")
        args.extend(tokenize(extra))

    sub = (fields.get("subcmd") or "").strip()
    if sub:
        if any(ch in sub for ch in ";&|<>`$"):
            raise RuntimeError("子命令含非法 shell 字符")
        args = tokenize(sub) + args

    # GMT 6.7: GDAL Translate with -outsize needs GDAL I/O on both sides.
    if (mod["name"] == "grdgdal" and "-Atranslate" in args
            and any(a.startswith("-F") and "-outsize" in a for a in args)
            and not any(a.startswith("-M") for a in args)
            and fields.get("opt_M_on") != "0"):
        args.append("-M")

    grids = fields.get("_grids")
    if isinstance(grids, list):
        for g in grids:
            g = str(g).strip()
            if g and f"-G{g}" not in args:
                args.append("-G" + g)

    if mod.get("name") in ("grdvector", "grdbarb"):
        comp2 = (fields.get("comp2_path") or "").strip()
        if comp2:
            at = 1 if args and not str(args[0]).startswith("-") else 0
            args.insert(at, comp2)

    args = split_frame_args(args)

    if mod.get("name") == "grdtrack":
        table = (fields.get("table_path") or "").strip()
        leading = []
        flags = []
        seen_flag = False
        for a in args:
            if not seen_flag and not str(a).startswith("-"):
                leading.append(a)
            else:
                seen_flag = True
                flags.append(a)
        if table and table in leading:
            leading = [x for x in leading if x != table]
        args = ([table] if table else []) + flags
        for g in leading:
            if g and f"-G{g}" not in args:
                args.append("-G" + g)

    args = finalize_args(mod.get("name") or "", args, uploads, job)
    return args, meta


def _wait_cancel(proc: subprocess.Popen, cancel, timeout: int = 1800) -> None:
    t0 = time.time()
    while proc.poll() is None:
        if cancel is not None and getattr(cancel, "is_set", lambda: False)():
            kill_tree(proc)
            raise RuntimeError("已停止")
        if time.time() - t0 > timeout:
            kill_tree(proc)
            raise TimeoutError("GMT 超时")
        time.sleep(0.05)


def run_module(ctx: dict, fields: dict, files: dict) -> dict:
    """ctx provides GMT, gmt_env, ROOT, OUTPUT, UPLOADS, WORK, run helpers."""
    catalog = ctx["catalog"]
    name = (fields.get("module") or "").strip()
    mod = module_by_name(catalog, name)
    if not mod:
        raise RuntimeError(f"未知模块: {name}")

    GMT = ctx["GMT"]
    if not GMT:
        raise RuntimeError("未找到 GMT")

    job = time.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:4]
    jobdir = ctx["WORK"] / f"mod_{job}"
    jobdir.mkdir(parents=True, exist_ok=True)

    args, meta = build_module_command(mod, fields, files, ctx["UPLOADS"], job)
    require_input_files(name, args)
    out_file = (fields.get("out_file") or "").strip().strip('"')
    redirect = str(fields.get("redirect_stdout", "1")).lower() in ("1", "true", "on", "yes")
    make_png = str(fields.get("make_png", "0")).lower() in ("1", "true", "on", "yes")
    png_name = re.sub(r"[^\w\-]+", "_", (fields.get("png_name") or f"{name}_{job}"))[:80]

    # -G only when user filled opt_G (already in args)\n
    log = ctx["Log"]()
    log.add(f"模块: {name} — {mod.get('title','')}")
    log.add(f"GMT: {GMT}")
    session = None
    produced_png = None
    stdout_text = ""
    stage_info: dict = {}
    t0 = time.time()

    try:
        if make_png:
            session = "mod_" + job
            fmt = f"png+E150"
            ctx["run_gmt"](["begin", png_name, fmt], jobdir, log, session=session)
            ctx["run_gmt"]([name] + args, jobdir, log, session=session)
            ctx["run_gmt"](["end"], jobdir, log, session=session)
            png_path = jobdir / f"{png_name}.png"
            if png_path.exists():
                final = ctx["OUTPUT"] / f"{png_name}.png"
                shutil.copy2(png_path, final)
                produced_png = final
            else:
                # some modules may produce pdf only depending on begin defaults
                for ext in ("png", "pdf"):
                    p = jobdir / f"{png_name}.{ext}"
                    if p.exists():
                        final = ctx["OUTPUT"] / p.name
                        shutil.copy2(p, final)
                        if ext == "png":
                            produced_png = final
        else:
            if name == "grdtrack":
                for piece in args:
                    if str(piece).startswith("-G") and not Path(str(piece)[2:]).is_file():
                        raise RuntimeError(f"grdtrack 找不到网格文件：{str(piece)[2:]}")
            staged_args, staged_cwd, stage_info = stage_call(args, jobdir, name)
            actual, text_result, message = compat67.plan(name,staged_args,staged_cwd)
            full = [GMT,*actual]
            if message:
                log.add(message)
            if actual:
                log.cmd(full)
            if stage_info:
                log.add("路径含非英文目录，已复制到 ASCII 工作目录。对照见 path_map.txt")
            env = ctx["gmt_env"]()
            for note in preflight(name, staged_args, staged_cwd, GMT, env):
                log.add("注意：" + note)
            jobdir = staged_cwd
            stdout_path = None
            if out_file and redirect and (name in _TABLE_WRITERS or not any(str(a).startswith("-G") for a in args)):
                stdout_path = Path(out_file)
                stdout_path.parent.mkdir(parents=True, exist_ok=True)
            cancel = ctx.get("cancel")
            if text_result is not None:
                stdout_text = text_result
                if stdout_path is not None and text_result:
                    stdout_path.write_text(text_result, encoding="utf-8")
                    log.add(f"标准输出已写入: {stdout_path}")
                else:
                    log.add(text_result[:20000])
            elif stdout_path is not None:
                import tempfile
                with open(stdout_path, "wb") as fo, tempfile.TemporaryFile() as errors:
                    proc = subprocess.Popen(full, cwd=str(jobdir), env=env, stdin=subprocess.DEVNULL, stdout=fo, stderr=errors)
                    _wait_cancel(proc, cancel)
                    errors.seek(0)
                    err_b = errors.read()
                    code = proc.returncode
                err = (err_b or b"").decode("utf-8", "replace")
                for line in err.splitlines():
                    if "[NOTICE]" in line or "courtesy of" in line:
                        continue
                    log.add(line)
                code, why, _kind = judge_result(name, code, err)
                if code != 0:
                    raise RuntimeError(f"GMT {name} 失败 exit {code}: " + (why or err.strip()[:500]))
                log.add(f"标准输出已写入: {stdout_path}")
            else:
                proc = subprocess.Popen(full, cwd=str(jobdir), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                box: dict = {}

                def _drain():
                    box["out"], box["err"] = proc.communicate()

                reader = threading.Thread(target=_drain, daemon=True)
                reader.start()
                _wait_cancel(proc, cancel)
                reader.join()
                compat67.finish(name,staged_args,actual,jobdir,proc.returncode)
                out_b, err_b = box.get("out"), box.get("err")
                stdout_text = (out_b or b"").decode("utf-8", "replace")
                err = (err_b or b"").decode("utf-8", "replace")
                for line in (stdout_text + "\n" + err).splitlines():
                    if not line.strip():
                        continue
                    if "[NOTICE]" in line or "courtesy of" in line:
                        continue
                    log.add(line)
                code, why, _kind = judge_result(name, proc.returncode, err)
                if code != 0:
                    raise RuntimeError(f"GMT {name} 失败 exit {code}: " + (why or (err.strip() or stdout_text.strip())[:500]))
                if out_file and stdout_text and redirect:
                    Path(out_file).parent.mkdir(parents=True, exist_ok=True)
                    Path(out_file).write_text(stdout_text, encoding="utf-8")
                    log.add(f"已保存输出到: {out_file}")
        stage_finish(stage_info)
    except Exception:
        stage_finish(stage_info)
        if session:
            abandon_session(GMT, jobdir, ctx["gmt_env"](session))
        raise

    log.add(f"耗时 {time.time()-t0:.1f} s")
    cmd_preview = "gmt " + name + " " + " ".join(args)
    result = {
        "ok": True,
        "module": name,
        "title": mod.get("title"),
        "command": cmd_preview,
        "jobdir": str(jobdir),
        "log": log.text(),
        "stdout": stdout_text[:20000],
        "out_file": out_file or None,
        "preview": None,
        "files": {},
        "paths": {},
        "gmt": GMT,
    }
    if produced_png:
        result["preview"] = f"/output/{produced_png.name}"
        result["files"]["png"] = f"/output/{produced_png.name}"
        result["paths"]["png"] = str(produced_png)
    if out_file and Path(out_file).exists():
        result["paths"]["out"] = out_file
    # pipeline memory
    ctx.setdefault("PIPELINE", []).append({
        "module": name,
        "out_file": out_file if out_file and Path(out_file).exists() else None,
        "png": str(produced_png) if produced_png else None,
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
    })
    ctx["PIPELINE"] = ctx["PIPELINE"][-30:]
    return result


# ------------------------------------------------------------------ workflow
SESSION_LAYERS = {"figure", "inset", "subplot"}
SKIP_MODULES = {"begin", "end"}
_TRUTHY = {"1", "true", "on", "yes"}


def _on(v) -> bool:
    return str(v).lower() in _TRUTHY


def _is_figure_layer(mod: dict | None) -> bool:
    if not mod:
        return False
    name = mod.get("name") or ""
    if name in SKIP_MODULES or name in ("clear", "docs", "movie", "batch"):
        return False
    if name in SESSION_LAYERS:
        return True
    return bool(mod.get("is_plotting"))


def _topo(ids: list[str], edges: list[tuple[str, str]], rank: dict | None = None) -> list[str]:
    rank = rank or {}
    indeg = {i: 0 for i in ids}
    outs: dict[str, list[str]] = {i: [] for i in ids}
    idset = set(ids)
    for a, b in edges:
        if a in idset and b in idset and a != b:
            outs[a].append(b)
            indeg[b] += 1

    def key(i: str):
        return rank.get(i, (0, 0, i))

    q = sorted([i for i in ids if indeg[i] == 0], key=key)
    order: list[str] = []
    while q:
        n = q.pop(0)
        order.append(n)
        for m in outs[n]:
            indeg[m] -= 1
            if indeg[m] == 0:
                q.append(m)
        q.sort(key=key)
    if len(order) != len(ids):
        raise RuntimeError("工作流连线成环了，请去掉回路后再运行")
    return order


def _coerce_fields(raw) -> dict:
    out = {}
    if not isinstance(raw, dict):
        return out
    for k, v in raw.items():
        if v is None:
            out[str(k)] = ""
        elif isinstance(v, bool):
            out[str(k)] = "1" if v else "0"
        else:
            out[str(k)] = str(v)
    return out


def _port(pid: str, ptype: str, label: str, multi: bool = False) -> dict:
    return {"id": pid, "type": ptype, "label": label, "multi": multi}


# 常用模块的端口按数据含义写死。其余模块由目录里的位置参数推导。
_PORT_OVERRIDE = {
    "grdcut": {"in": [_port("grid", "grid", "输入网格")], "out": [_port("grid", "grid", "输出网格")]},
    "grdgradient": {"in": [_port("grid", "grid", "输入网格")], "out": [_port("intensity", "intensity", "输出阴影")]},
    "grdsample": {"in": [_port("grid", "grid", "输入网格")], "out": [_port("grid", "grid", "输出网格")]},
    "grdfilter": {"in": [_port("grid", "grid", "输入网格")], "out": [_port("grid", "grid", "输出网格")]},
    "grdclip": {"in": [_port("grid", "grid", "输入网格")], "out": [_port("grid", "grid", "输出网格")]},
    "grdfill": {"in": [_port("grid", "grid", "输入网格")], "out": [_port("grid", "grid", "输出网格")]},
    "grdproject": {"in": [_port("grid", "grid", "输入网格")], "out": [_port("grid", "grid", "输出网格")]},
    "grd2xyz": {"in": [_port("grid", "grid", "输入网格")], "out": [_port("table", "table", "输出表")]},
    "grd2cpt": {"in": [_port("grid", "grid", "输入网格")], "out": [_port("cpt", "cpt", "输出色标")]},
    "makecpt": {"in": [], "out": [_port("cpt", "cpt", "输出色标")]},
    "xyz2grd": {"in": [_port("table", "table", "输入表")], "out": [_port("grid", "grid", "输出网格")]},
    "surface": {"in": [_port("table", "table", "输入表")], "out": [_port("grid", "grid", "输出网格")]},
    "blockmean": {"in": [_port("table", "table", "输入表")], "out": [_port("table", "table", "输出表")]},
    "blockmedian": {"in": [_port("table", "table", "输入表")], "out": [_port("table", "table", "输出表")]},
    "blockmode": {"in": [_port("table", "table", "输入表")], "out": [_port("table", "table", "输出表")]},
    "nearneighbor": {"in": [_port("table", "table", "输入表")], "out": [_port("grid", "grid", "输出网格")]},
    "triangulate": {"in": [_port("table", "table", "输入表")], "out": [_port("grid", "grid", "输出网格")]},
    "greenspline": {"in": [_port("table", "table", "输入表")], "out": [_port("grid", "grid", "输出网格")]},
    "sphinterpolate": {"in": [_port("table", "table", "输入表")], "out": [_port("grid", "grid", "输出网格")]},
    "grdtrack": {
        "in": [_port("table", "table", "位置表"), _port("grid", "grid", "网格", True)],
        "out": [_port("table", "table", "采样结果")],
    },
    "grdvector": {
        "in": [_port("grid", "grid", "东向分量"), _port("comp2", "grid", "北向分量"), _port("layer", "layer", "图层")],
        "out": [_port("layer", "layer", "图层")],
    },
    "grdbarb": {
        "in": [_port("grid", "grid", "东向分量"), _port("comp2", "grid", "北向分量"), _port("layer", "layer", "图层")],
        "out": [_port("layer", "layer", "图层")],
    },
    "grdimage": {
        "in": [_port("layer", "layer", "图层"), _port("grid", "grid", "网格"), _port("intensity", "intensity", "阴影"), _port("cpt", "cpt", "色标")],
        "out": [_port("layer", "layer", "图层")],
    },
    "grdview": {
        "in": [_port("layer", "layer", "图层"), _port("grid", "grid", "网格"), _port("intensity", "intensity", "阴影"), _port("cpt", "cpt", "色标")],
        "out": [_port("layer", "layer", "图层")],
    },
    "grdcontour": {
        "in": [_port("grid", "grid", "网格"), _port("cpt", "cpt", "色标"), _port("layer", "layer", "图层")],
        "out": [_port("layer", "layer", "图层")],
    },
    "coast": {"in": [_port("layer", "layer", "输入图层")], "out": [_port("layer", "layer", "输出图层")]},
    "colorbar": {"in": [_port("cpt", "cpt", "色标"), _port("layer", "layer", "输入图层")], "out": []},
    "basemap": {"in": [_port("layer", "layer", "输入图层")], "out": [_port("layer", "layer", "输出图层")]},
    "plot": {
        "in": [_port("table", "table", "输入表"), _port("layer", "layer", "输入图层")],
        "out": [_port("layer", "layer", "输出图层")],
    },
    "plot3d": {
        "in": [_port("table", "table", "输入表"), _port("layer", "layer", "输入图层")],
        "out": [_port("layer", "layer", "输出图层")],
    },
    "text": {
        "in": [_port("table", "table", "注记表"), _port("layer", "layer", "输入图层")],
        "out": [_port("layer", "layer", "输出图层")],
    },
    "legend": {"in": [_port("layer", "layer", "输入图层")], "out": [_port("layer", "layer", "输出图层")]},
    "contour": {
        "in": [_port("table", "table", "输入表"), _port("cpt", "cpt", "色标"), _port("layer", "layer", "图层")],
        "out": [_port("layer", "layer", "图层")],
    },
    "image": {
        "in": [_port("file", "file", "图片"), _port("layer", "layer", "图层")],
        "out": [_port("layer", "layer", "图层")],
    },
    "begin": {"in": [], "out": []},
    "end": {"in": [], "out": []},
    "clear": {"in": [], "out": []},
    "docs": {"in": [], "out": []},
    "project": {"in": [_port("table", "table", "输入表")], "out": [_port("table", "table", "输出点表")]},
    "grdinfo": {"in": [_port("grid", "grid", "输入网格")], "out": [_port("text", "text", "网格信息")]},
    "gmtinfo": {"in": [_port("table", "table", "输入表")], "out": [_port("text", "text", "表格信息")]},
    "mapproject": {"in": [_port("table", "table", "输入表")], "out": [_port("table", "table", "输出表")]},
    "sample1d": {"in": [_port("table", "table", "输入表")], "out": [_port("table", "table", "输出表")]},
    "gmtmath": {"in": [_port("table", "table", "输入表")], "out": [_port("table", "table", "输出表")]},
    "gmtconvert": {"in": [_port("table", "table", "输入表")], "out": [_port("table", "table", "输出表")]},
    "gmtselect": {"in": [_port("table", "table", "输入表")], "out": [_port("table", "table", "输出表")]},
}

# 这些模块的 -G 是输出网格。project 的 -G 是测线间距，不能算在这里。
_GRID_PRODUCTS = {
    "sphdistance",
    "grdblend", "grdconvert", "grdedit", "grdflexure", "grdlandmask", "grdmask",
    "grdpaste", "grdtrend", "sph2grd", "img2grd", "segy2grd", "grdfft",
    "grdinterpolate", "grdredpol", "grdseamount", "grdgdal",
}
_TABLE_PRODUCTS = {
    "mlconverter", "x2sys_merge", "x2sys_list", "x2sys_solve",
    "filter1d", "fitcircle", "gmtconnect", "gmtregress", "gmtsimplify", "gmtspatial",
    "gmtsplit", "gmtvector", "trend1d", "trend2d", "project", "mapproject", "sample1d",
}
_INFO_MODULES = {"grdinfo", "gmtinfo", "grdvolume"}
# 名字不以 grd 开头、但位置参数确实是网格的模块
_GRID_INPUTS = {"dimfilter", "gravfft"}

_GRID_WRITERS = {
    "sphdistance",
    "grdcut", "grdgradient", "grdsample", "grdfilter", "grdclip", "grdfill", "grdproject",
    "surface", "xyz2grd", "nearneighbor", "triangulate", "greenspline", "sphinterpolate",
}
_TABLE_WRITERS = {"mlconverter", "x2sys_merge", "blockmean", "blockmedian", "blockmode", "grdtrack", "grd2xyz", "gmtconvert", "gmtselect", "project", "mapproject", "sample1d",
                  "mgd77list", "x2sys_cross", "x2sys_datalist", "x2sys_list", "x2sys_report", "x2sys_solve", "x2sys_get"}
_CPT_WRITERS = {"makecpt", "grd2cpt"}
_KNOWN_SAMPLES = {
    "chrons.gmt", "mechanisms_aki.txt", "sample_grid_wpac.grd", "sample_xyz_wpac.txt", "overlay_points.txt", "wpac_120_160_10m.grd",
}


def module_ports(mod: dict | None) -> dict:
    if not mod:
        return {"in": [], "out": []}
    name = mod.get("name") or ""
    if name in _PORT_OVERRIDE:
        return {"in": list(_PORT_OVERRIDE[name]["in"]), "out": list(_PORT_OVERRIDE[name]["out"])}
    ins, outs = [], []
    plotting = _is_figure_layer(mod)
    for pos in mod.get("positionals") or []:
        pid = pos.get("id") or "in"
        if pos.get("type") == "file":
            if name in _TABLE_PRODUCTS or pid == "table":
                ptype = "table"
            elif pid.startswith("infile") and (name.startswith("grd") or name in _GRID_INPUTS):
                ptype = "grid" if name not in _TABLE_PRODUCTS else "table"
            else:
                ptype = "file"
        else:
            ptype = "text"
        ins.append(_port(pid, ptype, str(pos.get("label") or pid)[:16]))
    if name in ("meca","coupe"):
        ins.append(_port("cpt","cpt","深度色标"))
    if plotting:
        if not any(p["type"] == "layer" for p in ins):
            ins.insert(0, _port("layer", "layer", "输入图层"))
        outs.append(_port("layer", "layer", "输出图层"))
    elif name in _GRID_PRODUCTS:
        outs.append(_port("grid", "grid", "输出网格"))
    elif name in _TABLE_PRODUCTS:
        outs.append(_port("table", "table", "输出表"))
    elif name in _INFO_MODULES:
        outs.append(_port("text", "text", "文本信息"))
    elif name not in ("begin", "end", "clear", "docs"):
        outs.append(_port("out", "file", "输出"))
    return {"in": ins, "out": outs}


def _find_port(ports: list[dict], pid: str) -> dict | None:
    for p in ports:
        if p["id"] == pid:
            return p
    return None


def infer_edge(src_mod: dict, dst_mod: dict) -> dict | None:
    """唯一能对上的端口就自动接上。对不上返回 None，让用户重连。"""
    sp, dp = module_ports(src_mod), module_ports(dst_mod)
    pairs = []
    for o in sp["out"]:
        for i in dp["in"]:
            if o["type"] == i["type"]:
                kind = "layer" if o["type"] == "layer" else "data"
                pairs.append((o["id"], i["id"], kind, o["type"]))
    data = [p for p in pairs if p[2] == "data"]
    layers = [p for p in pairs if p[2] == "layer"]
    chosen = data if len(data) == 1 else layers[:1] if not data and layers else []
    if len(data) > 1:
        # 同一类型只出现一次时可以接，例如多个不同 id 但类型都是 grid 且只有一对同 id
        types = {}
        for p in data:
            types.setdefault(p[3], []).append(p)
        uniq = [v[0] for v in types.values() if len(v) == 1]
        if len(uniq) == 1:
            chosen = uniq
        else:
            return None
    if not chosen:
        return None
    op, ip, kind, _t = chosen[0]
    return {"from_port": op, "to_port": ip, "kind": kind}


def _num(v, default: float) -> float:
    if v is None or v == "":
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def relocate_sample(path: str, root: Path) -> str:
    if not path:
        return path
    p = Path(path)
    if p.is_file():
        return str(p.resolve())
    name = p.name
    if name in _KNOWN_SAMPLES:
        cand = root / "sample" / name
        if cand.is_file():
            return str(cand)
    if not p.is_absolute():
        cand = root / p
        if cand.is_file():
            return str(cand)
    return path


def migrate_workflow(snap: dict, catalog: dict, root: Path) -> tuple[dict, list[str]]:
    """旧 from/to 连线能唯一推断的自动补端口。坐标 0 保持 0。不删未知模块。"""
    warnings: list[str] = []
    out = {
        "version": 2,
        "name": str((snap or {}).get("name") or "未命名"),
        "dpi": (snap or {}).get("dpi") or 160,
        "nodes": [],
        "edges": [],
    }
    by_id = {}
    for i, raw in enumerate((snap or {}).get("nodes") or []):
        if not isinstance(raw, dict):
            continue
        nid = str(raw.get("id") or f"n{i}")
        fields = _coerce_fields(raw.get("fields"))
        for key, val in list(fields.items()):
            if key.endswith("_path") or key in ("opt_G", "out_file"):
                fields[key] = relocate_sample(val, root)
        x = _num(raw["x"], 40.0) if "x" in raw and raw.get("x") is not None else 40.0
        y = _num(raw["y"], 40.0) if "y" in raw and raw.get("y") is not None else 40.0
        node = {
            "id": nid,
            "module": str(raw.get("module") or ""),
            "x": x,
            "y": y,
            "seq": raw.get("seq") if raw.get("seq") is not None else i,
            "fields": fields,
        }
        if node["module"] in _TABLE_PRODUCTS and fields.get("infile_path") and not fields.get("table_path"):
            fields["table_path"]=fields.pop("infile_path")
        if node["module"] in ("grdmask", "grdseamount", "mask") and fields.get("infile_path") and not fields.get("table_path"):
            fields["table_path"] = fields.pop("infile_path")
            warnings.append(f"{node['module']} 只读点表或多边形表，原“输入网格”里的文件已移到“输入表格”")
        if not module_by_name(catalog, node["module"]):
            warnings.append(f"模块 {node['module']} 不在当前目录里，节点已保留")
        else:
            try:
                changed = sync_friendly(node["module"], fields)
            except Exception:
                changed = []
            if changed:
                warnings.append(
                    f"歧义：{node['module']} 节点的专用字段和高级页不一致，已按专用字段统一（"
                    + "；".join(changed) + "）。原工程文件没有改动。"
                )
        out["nodes"].append(node)
        by_id[nid] = node
    for i, raw in enumerate((snap or {}).get("edges") or []):
        if not isinstance(raw, dict):
            continue
        a = str(raw.get("from") or raw.get("src") or "")
        b = str(raw.get("to") or raw.get("dst") or "")
        edge = {
            "id": str(raw.get("id") or f"e{i}"),
            "from": a,
            "to": b,
            "from_port": str(raw.get("from_port") or ""),
            "to_port": str(raw.get("to_port") or ""),
            "kind": str(raw.get("kind") or ""),
        }
        if a not in by_id or b not in by_id or a == b:
            warnings.append(f"连线 {a} → {b} 悬空或自环，已跳过")
            continue
        if not edge["from_port"] or not edge["to_port"]:
            sm = module_by_name(catalog, by_id[a]["module"])
            dm = module_by_name(catalog, by_id[b]["module"])
            guessed = infer_edge(sm, dm) if sm and dm else None
            if guessed:
                edge.update(guessed)
            else:
                warnings.append(f"{by_id[a]['module']} → {by_id[b]['module']} 的连线对不上端口，请重连")
        out["edges"].append(edge)
    return out, warnings


def atomic_replace_copy(src: Path, dest: Path) -> None:
    """先写入同目录临时文件，再替换。不改源文件。"""
    src = Path(src)
    dest = Path(dest)
    if not src.is_file():
        raise FileNotFoundError(f"源文件不存在: {src}")
    if src.resolve() == dest.resolve():
        raise RuntimeError(f"不能把源文件覆盖成自己: {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    data = src.read_bytes()
    tmp.write_bytes(data)
    if tmp.stat().st_size != len(data):
        tmp.unlink(missing_ok=True)
        raise OSError(f"写入不完整: {dest}")
    os.replace(tmp, dest)


REGION_KEYS = ("region_w", "region_e", "region_s", "region_n")

# 每种投影按 GMT 6.7 语法排列的参数。必填项缺了不出命令。
# 键：proj_lon0 中央经线，proj_lat0 原点或中心纬度，proj_lat1/proj_lat2 标准纬线，
# proj_horizon 地平距离，proj_zone UTM 带号，proj_height 线性投影的图高。
PROJ_PARAMS = {
    "lon0": ("proj_lon0", "中央经线", "°"),
    "lat0": ("proj_lat0", "原点纬度", "°"),
    "lat1": ("proj_lat1", "标准纬线 1", "°"),
    "lat2": ("proj_lat2", "标准纬线 2", "°"),
    "horizon": ("proj_horizon", "地平距离", "°"),
    "zone": ("proj_zone", "UTM 带号", ""),
}
PROJECTIONS = {
    "M": {"name": "墨卡托", "req": [], "opt": ["lon0", "lat0"]},
    "Q": {"name": "等距圆柱", "req": [], "opt": ["lon0", "lat0"]},
    "Y": {"name": "等积圆柱", "req": [], "opt": ["lon0", "lat0"]},
    "J": {"name": "米勒圆柱", "req": [], "opt": ["lon0"]},
    "C": {"name": "卡西尼", "req": ["lon0", "lat0"], "opt": []},
    "T": {"name": "横轴墨卡托", "req": ["lon0"], "opt": ["lat0"]},
    "U": {"name": "UTM", "req": ["zone"], "opt": []},
    "L": {"name": "兰勃特正形圆锥", "req": ["lon0", "lat0", "lat1", "lat2"], "opt": []},
    "B": {"name": "阿尔伯斯等积圆锥", "req": ["lon0", "lat0", "lat1", "lat2"], "opt": []},
    "D": {"name": "等距圆锥", "req": ["lon0", "lat0", "lat1", "lat2"], "opt": []},
    "W": {"name": "摩尔威德", "req": [], "opt": ["lon0"]},
    "N": {"name": "罗宾逊", "req": [], "opt": ["lon0"]},
    "R": {"name": "温克尔三重", "req": [], "opt": ["lon0"]},
    "H": {"name": "哈默", "req": [], "opt": ["lon0"]},
    "I": {"name": "正弦", "req": [], "opt": ["lon0"]},
    "G": {"name": "正射", "req": ["lon0", "lat0"], "opt": ["horizon"]},
    "A": {"name": "兰勃特方位等积", "req": ["lon0", "lat0"], "opt": ["horizon"]},
    "E": {"name": "方位等距", "req": ["lon0", "lat0"], "opt": ["horizon"]},
    "S": {"name": "极射赤面", "req": ["lon0", "lat0"], "opt": ["horizon"]},
    "X": {"name": "线性直角", "req": [], "opt": []},
    "P": {"name": "极坐标", "req": [], "opt": []},
}


def projection_fields(code: str) -> list[tuple[str, str, str, bool]]:
    """(字段键, 中文名, 单位, 是否必填)，按命令里的先后顺序。"""
    spec = PROJECTIONS.get((code or "").upper())
    if not spec:
        return []
    out = []
    for key in spec["req"] + spec["opt"]:
        fk, label, unit = PROJ_PARAMS[key]
        out.append((fk, label, unit, key in spec["req"]))
    return out


def _num_ok(text: str) -> bool:
    try:
        float(str(text).strip().rstrip("dDeEwWnNsS"))
        return True
    except ValueError:
        return False


def projection_arg(fields: dict) -> tuple[str, list[str]]:
    """由专用字段拼出 -J 的值。返回 (值, 缺项说明)。缺必填项时值为空。"""
    code = (fields.get("proj_code") or "").strip().upper()
    spec = PROJECTIONS.get(code)
    if not spec:
        return "", [f"不认识的投影代码 {code}"] if code else []
    problems = []
    parts = []
    for key in spec["req"]:
        fk, label, _unit = PROJ_PARAMS[key]
        val = str(fields.get(fk) or "").strip()
        if not val:
            problems.append(f"缺少{label}")
        elif key != "zone" and not _num_ok(val):
            problems.append(f"{label}「{val}」不是数字")
        parts.append(val)
    seen_gap = False
    for key in spec["opt"]:
        fk, label, _unit = PROJ_PARAMS[key]
        val = str(fields.get(fk) or "").strip()
        if not val:
            seen_gap = True
            continue
        if seen_gap:
            problems.append(f"填了{label}就必须先填前面的中央经线")
            continue
        if not _num_ok(val):
            problems.append(f"{label}「{val}」不是数字")
        parts.append(val)
    mode = (fields.get("proj_size_mode") or "width").strip()
    if mode == "scale":
        scale = str(fields.get("proj_scale") or "").strip()
        if not scale:
            problems.append("缺少比例尺，例如 1:5000000")
        size = scale
        letter = code.lower()
    else:
        width = str(fields.get("width_cm") or "").strip()
        if not width:
            problems.append("缺少图宽")
        elif not _num_ok(width) or float(width) <= 0:
            problems.append(f"图宽「{width}」必须是正数")
        unit = (fields.get("width_unit") or "c").strip() or "c"
        size = f"{width}{unit}"
        if code == "X" and str(fields.get("proj_height") or "").strip():
            size += f"/{str(fields['proj_height']).strip()}{unit}"
        letter = code
    if code == "U" and parts and not re.fullmatch(r"-?\d{1,2}[A-Za-z]?", parts[0]):
        problems.append(f"UTM 带号「{parts[0]}」应写成 51N 这样的形式")
    if problems:
        return "", problems
    return letter + "/".join(parts + [size]), []


def parse_projection(text: str) -> dict | None:
    """把高级页的 -J 拆回专用字段。认不出的返回 None，交给高级值原样使用。"""
    s = (text or "").strip()
    if s.startswith("-J"):
        s = s[2:]
    m = re.fullmatch(r"([A-Za-z])(.*)", s)
    if not m:
        return None
    letter, rest = m.group(1), m.group(2)
    code = letter.upper()
    spec = PROJECTIONS.get(code)
    if not spec or not rest:
        return None
    pieces = rest.split("/")
    out = {k[0]: "" for k in PROJ_PARAMS.values()}
    out.update({"proj_code": code, "proj_height": ""})
    if letter.islower() and code != "X":
        out["proj_size_mode"] = "scale"
        out["proj_scale"] = pieces[-1]
        size_parts = [pieces[-1]]
        head = pieces[:-1]
    else:
        out["proj_size_mode"] = "width"
        if code == "X" and len(pieces) == 2:
            head, size_parts = [], pieces
        else:
            head, size_parts = pieces[:-1], [pieces[-1]]
        wm = re.fullmatch(r"([0-9.]+)([cip]?)", size_parts[0])
        if not wm:
            return None
        out["width_cm"] = wm.group(1)
        out["width_unit"] = wm.group(2) or "c"
        if len(size_parts) == 2:
            hm = re.fullmatch(r"([0-9.]+)([cip]?)", size_parts[1])
            if not hm:
                return None
            out["proj_height"] = hm.group(1)
    keys = spec["req"] + spec["opt"]
    if len(head) < len(spec["req"]) or len(head) > len(keys):
        return None
    for key, val in zip(keys, head):
        out[PROJ_PARAMS[key][0]] = val
    return out


def parse_region(text: str) -> dict | None:
    s = (text or "").strip()
    if s.startswith("-R"):
        s = s[2:]
    parts = s.split("/")
    if len(parts) != 4 or not all(_num_ok(p) for p in parts):
        return None
    return dict(zip(REGION_KEYS, (p.strip() for p in parts)))


def compose_region(fields: dict) -> str:
    if all(str(fields.get(k) or "").strip() for k in REGION_KEYS):
        return "/".join(str(fields[k]).strip() for k in REGION_KEYS)
    return ""


def sync_friendly(name: str, fields: dict) -> list[str]:
    """专用字段是唯一来源：完整时覆盖高级页的 -R/-J。返回被覆盖掉的旧值说明。"""
    import gmt_semantics
    changed = []
    if gmt_semantics.binds_region(name):
        region = compose_region(fields)
        old = str(fields.get("opt_R") or "").strip()
        if region and old != region:
            if old:
                changed.append(f"-R {old} → {region}")
            fields["opt_R"] = region
            if fields.get("opt_R_on") != "0":
                fields["opt_R_on"] = "1"
    if gmt_semantics.binds_projection(name) and (fields.get("proj_code") or "").strip():
        value, problems = projection_arg(fields)
        old = str(fields.get("opt_J") or "").strip()
        if value and old != value:
            if old:
                changed.append(f"-J {old} → {value}")
            fields["opt_J"] = value
            if fields.get("opt_J_on") != "0":
                fields["opt_J_on"] = "1"
    return changed


def _assembled_or_raw(node: dict) -> dict:
    try:
        return _assemble_friendly(node["module"], node["fields"])
    except ValueError:
        return node["fields"]


def _assemble_friendly(name: str, fields: dict) -> dict:
    import gmt_semantics
    fields = dict(fields)
    if gmt_semantics.binds_region(name):
        region = compose_region(fields)
        if not region and any(str(fields.get(k) or "").strip() for k in REGION_KEYS):
            raise ValueError("请补全西、东、南、北四界，或清空四项以沿用图层范围。")
        if region:
            fields["opt_R"] = region
            if fields.get("opt_R_on") != "0":
                fields["opt_R_on"] = "1"
    if gmt_semantics.binds_projection(name) and (fields.get("proj_code") or "").strip():
        value, problems = projection_arg(fields)
        if problems:
            label = PROJECTIONS.get(fields["proj_code"].strip().upper(), {}).get("name", fields["proj_code"])
            raise ValueError(f"{name} 的投影「{label}」不完整：" + "；".join(problems))
        fields["opt_J"] = value
        if fields.get("opt_J_on") != "0":
            fields["opt_J_on"] = "1"
    if fields.get("show_frame") == "0":
        fields["opt_B_on"] = "0"
    elif fields.get("show_frame") == "1" and not (fields.get("opt_B") or "").strip():
        fields["opt_B"] = "af"
        fields["opt_B_on"] = "1"
    if name == "coast" and (fields.get("pen_w") or "").strip() and not (fields.get("opt_W") or "").strip():
        fields["opt_W"] = f"{fields['pen_w']}p,40/40/40"
        fields["opt_W_on"] = "1"
    if name == "grdgradient" and (fields.get("azimuth") or "").strip() and not (fields.get("opt_A") or "").strip():
        fields["opt_A"] = str(fields["azimuth"]).replace("°", "")
        fields["opt_A_on"] = "1"
        if not (fields.get("opt_N") or "").strip():
            fields["opt_N"] = "t1"
            fields["opt_N_on"] = "1"
    if gmt_semantics.binds_cpt(name):
        if name == "makecpt":
            picked = (fields.get("cpt_name") or "").strip()
            if picked:
                fields["opt_C"] = picked
                fields["opt_C_on"] = "1"
            elif (fields.get("opt_C") or "").strip():
                fields["opt_C_on"] = fields.get("opt_C_on") or "1"
            if (fields.get("cpt_range") or "").strip() and not (fields.get("opt_T") or "").strip():
                fields["opt_T"] = fields["cpt_range"]
                fields["opt_T_on"] = "1"
        elif (fields.get("cpt_name") or "").strip() and fields.get("src_cpt") != "link" and not (fields.get("opt_C") or "").strip():
            fields["opt_C"] = fields["cpt_name"]
            fields["opt_C_on"] = "1"
    if name == "colorbar" and (fields.get("bar_pos") or "") == "bottom" and not (fields.get("opt_D") or "").strip():
        w = (fields.get("width_cm") or "12").strip() or "12"
        fields["opt_D"] = f"JBC+w{w}c/0.35c+o0/0.7c+h"
        fields["opt_D_on"] = "1"
        if fields.get("show_frame") != "0" and not (fields.get("opt_B") or "").strip():
            fields["opt_B"] = "af"
            fields["opt_B_on"] = "1"
    elif name == "colorbar" and (fields.get("bar_pos") or "") == "right" and not (fields.get("opt_D") or "").strip():
        fields["opt_D"] = "JRM+w8c/0.35c+o0.55c/0"
        fields["opt_D_on"] = "1"
        if fields.get("show_frame") != "0" and not (fields.get("opt_B") or "").strip():
            fields["opt_B"] = "af"
            fields["opt_B_on"] = "1"
    return fields


def _grid_region(ctx: dict, path: str) -> str:
    if not path or not Path(path).is_file():
        return ""
    try:
        p = subprocess.run(
            [ctx["GMT"], "grdinfo", path, "-C"],
            capture_output=True, env=ctx["gmt_env"](), timeout=60,
        )
    except Exception:
        return ""
    parts = (p.stdout or b"").decode("utf-8", "replace").split()
    if p.returncode != 0:
        return ""
    nums = []
    for part in parts:
        try:
            float(part)
        except ValueError:
            continue
        nums.append(part)
    if len(nums) < 4:
        return ""
    return "/".join(nums[:4])


def _apply_ports(mod: dict, fields: dict, incoming: list[dict], products: dict, nodes: dict) -> dict:
    fields = dict(fields)
    ports = module_ports(mod)
    by_port: dict[str, list[str]] = {}
    for edge in incoming:
        src = nodes.get(edge["from"])
        if not src:
            continue
        prod = (products.get(edge["from"]) or {}).get(edge["from_port"])
        if edge.get("kind") == "layer" or not prod:
            continue
        by_port.setdefault(edge["to_port"], []).append(prod)
    name = mod.get("name") or ""
    for port in ports["in"]:
        paths = by_port.get(port["id"]) or []
        pid, ptype = port["id"], port["type"]
        if ptype == "grid" and port.get("multi"):
            fields["_grids"] = _resolve_multi_grids(fields, paths)
            continue
        if not paths:
            continue
        if ptype == "grid" and pid == "comp2":
            fields["comp2_path"] = paths[-1]
            continue
        if ptype == "grid":
            explicit = (fields.get("infile_path") or "").strip()
            choice = (fields.get("src_grid") or "").strip()
            if explicit and choice == "file":
                continue
            if explicit and choice not in ("link", "file"):
                raise RuntimeError(f"{name} 同时有网格文件和上游连线，请在参数里选择用哪一个")
            fields["infile_path"] = paths[-1]
            fields["src_grid"] = "link"
        elif ptype == "table":
            explicit = (fields.get("table_path") or "").strip()
            choice = (fields.get("src_table") or "").strip()
            if explicit and choice == "file":
                continue
            if explicit and choice not in ("link", "file"):
                raise RuntimeError(f"{name} 同时有表格文件和上游连线，请在参数里选择用哪一个")
            fields["table_path"] = paths[-1]
            fields["src_table"] = "link"
        elif ptype == "cpt":
            choice = (fields.get("src_cpt") or "").strip()
            explicit = (fields.get("opt_C") or "").strip()
            is_file = explicit.lower().endswith((".cpt", ".nc")) or (explicit and Path(explicit).is_file())
            if explicit and choice == "file":
                continue
            if is_file and choice not in ("link", "file"):
                raise RuntimeError(f"{name} 同时有色标文件和上游连线，请在参数里选择用哪一个")
            fields["opt_C"] = paths[-1]
            fields["opt_C_on"] = "1"
            fields["src_cpt"] = "link"
        elif ptype == "intensity":
            choice = (fields.get("src_intensity") or "").strip()
            explicit = (fields.get("intensity_path") or "").strip()
            if str(fields.get("hillshade", "")) == "0":
                fields["opt_I_on"] = "0"
                continue
            if choice == "manual":
                continue
            if paths and choice != "file":
                fields["opt_I"] = paths[-1]
                fields["opt_I_on"] = "1"
                fields["src_intensity"] = "link"
            elif explicit:
                fields["opt_I"] = explicit
                fields["opt_I_on"] = "1"
                fields["src_intensity"] = "file"
        elif ptype == "file":
            fields["infile_path" if pid in ("infile","file","") else pid+"_path"] = paths[-1]
    if str(fields.get("hillshade", "")) == "0":
        fields["opt_I_on"] = "0"
    elif fields.get("src_intensity") == "manual":
        pass
    elif (fields.get("intensity_path") or "").strip() and (fields.get("src_intensity") or "") == "file":
        fields["opt_I"] = fields["intensity_path"].strip()
        fields["opt_I_on"] = "1"
    elif str(fields.get("hillshade", "")) == "1" and not _on(fields.get("opt_I_on")) and not (fields.get("opt_I") or "").strip():
        fields["opt_I"] = "+d"
        fields["opt_I_on"] = "1"
    return fields


def _resolve_cpt_fields(ctx: dict, fields: dict) -> dict:
    root = ctx.get("ROOT")
    if root and (fields.get("opt_C") or "").strip():
        import cpt_colors
        fields["opt_C"] = cpt_colors.resolve_for_gmt(Path(root), fields["opt_C"])
    return fields


def _ensure_outputs(name: str, fields: dict, jobdir: Path, nid: str) -> dict:
    fields = dict(fields)
    if name in _GRID_WRITERS and not (fields.get("opt_G") or "").strip():
        fields["opt_G"] = str(jobdir / f"{nid}.nc")
        fields["opt_G_on"] = "1"
    if name in _CPT_WRITERS and not (fields.get("out_file") or "").strip():
        fields["out_file"] = str(jobdir / f"{nid}.cpt")
        fields["redirect_stdout"] = "1"
    if name in _TABLE_WRITERS and not (fields.get("out_file") or "").strip():
        fields["out_file"] = str(jobdir / f"{nid}.txt")
        fields["redirect_stdout"] = "1"
    return fields


def _collect_products(mod: dict, fields: dict, assume: bool = False) -> dict:
    produced = {}
    outs = module_ports(mod)["out"]
    g = (fields.get("opt_G") or "").strip()
    if g and (assume or Path(g).is_file()):
        for port in outs:
            if port["type"] in ("grid", "intensity"):
                produced[port["id"]] = g
                break
    out_file = (fields.get("out_file") or "").strip()
    if out_file and (assume or Path(out_file).is_file()):
        for port in outs:
            if port["id"] not in produced and port["type"] in ("cpt", "table", "file", "text"):
                produced[port["id"]] = out_file
                break
    return produced


def _ancestors(targets: set[str], edges: list[tuple[str, str]]) -> set[str]:
    want = set(targets)
    changed = True
    while changed:
        changed = False
        for a, b in edges:
            if b in want and a not in want:
                want.add(a)
                changed = True
    return want


def _inherit_rj(fields: dict, nid: str, nodes: dict, edges: list[tuple[str, str]]) -> dict:
    fields = dict(fields)
    if (fields.get("opt_R") or "").strip() and (fields.get("opt_J") or "").strip():
        return fields
    anc = _ancestors({nid}, edges)
    anc.discard(nid)
    ordered = [i for i in nodes if i in anc]
    for aid in reversed(ordered):
        src = nodes[aid]["fields"]
        if not (fields.get("opt_R") or "").strip() and (src.get("opt_R") or "").strip() and _on(src.get("opt_R_on", "1")):
            fields["opt_R"] = src["opt_R"]
            fields["opt_R_on"] = "1"
        if not (fields.get("opt_J") or "").strip() and (src.get("opt_J") or "").strip() and _on(src.get("opt_J_on", "1")):
            fields["opt_J"] = src["opt_J"]
            fields["opt_J_on"] = "1"
    return fields


def run_workflow(ctx: dict, spec: dict) -> dict:
    """按端口传数据。成图模块靠图层连线收进同一次 gmt begin/end。"""
    catalog = ctx["catalog"]
    GMT = ctx["GMT"]
    if not GMT:
        return {"ok": False, "error": "未找到 GMT", "log": "", "node_status": {}}
    if ctx.get("cancel") is not None and ctx["cancel"].is_set():
        ids = [str(n.get("id")) for n in (spec.get("nodes") or []) if isinstance(n, dict)]
        return {"ok": False, "error": "已停止", "log": "已停止", "cancelled": True,
                "node_status": {i: "cancelled" for i in ids}}

    nodes_in = spec.get("nodes") or []
    if not isinstance(nodes_in, list) or not nodes_in:
        return {"ok": False, "error": "工作流是空的", "log": "", "node_status": {}}

    nodes: dict[str, dict] = {}
    order_ids: list[str] = []
    raw_by_id: dict[str, dict] = {}
    for idx, raw in enumerate(nodes_in):
        if not isinstance(raw, dict):
            continue
        nid = str(raw.get("id") or "").strip()
        name = str(raw.get("module") or "").strip()
        if not nid or not name or nid in nodes:
            continue
        if name == "__quick__":
            continue
        mod = module_by_name(catalog, name)
        if not mod:
            return {"ok": False, "error": f"未知模块: {name}", "log": "", "node_status": {nid: "error"}}
        raw_by_id[nid] = raw
        nodes[nid] = {
            "id": nid,
            "module": name,
            "mod": mod,
            "fields": _coerce_fields(raw.get("fields")),
            "x": raw.get("x") if raw.get("x") is not None else 0,
            "y": raw.get("y") if raw.get("y") is not None else 0,
            "seq": raw.get("seq") if raw.get("seq") is not None else idx,
        }
        order_ids.append(nid)
    if not nodes:
        return {"ok": False, "error": "没有可运行的 GMT 模块", "log": "", "node_status": {}}

    edges: list[dict] = []
    bare: list[tuple[str, str]] = []
    for e in spec.get("edges") or []:
        if not isinstance(e, dict):
            continue
        a, b = str(e.get("from") or e.get("src") or ""), str(e.get("to") or e.get("dst") or "")
        if a not in nodes or b not in nodes or a == b:
            continue
        edge = {
            "from": a, "to": b,
            "from_port": str(e.get("from_port") or ""),
            "to_port": str(e.get("to_port") or ""),
            "kind": str(e.get("kind") or ""),
        }
        if not edge["from_port"] or not edge["to_port"]:
            guessed = infer_edge(nodes[a]["mod"], nodes[b]["mod"])
            if not guessed:
                return {
                    "ok": False,
                    "error": f"{nodes[a]['module']} → {nodes[b]['module']} 的连线对不上端口，请按数据类型重连",
                    "log": "",
                    "node_status": {},
                }
            edge.update(guessed)
        sp = _find_port(module_ports(nodes[a]["mod"])["out"], edge["from_port"])
        dp = _find_port(module_ports(nodes[b]["mod"])["in"], edge["to_port"])
        if not sp or not dp or sp["type"] != dp["type"]:
            return {
                "ok": False,
                "error": f"{nodes[a]['module']} 的 {edge['from_port']} 不能接到 {nodes[b]['module']} 的 {edge['to_port']}",
                "log": "",
                "node_status": {},
            }
        if not edge["kind"]:
            edge["kind"] = "layer" if sp["type"] == "layer" else "data"
        edges.append(edge)
        bare.append((a, b))

    try:
        dpi = int(spec.get("dpi") or 160)
    except (TypeError, ValueError):
        dpi = 160
    dpi = max(72, min(600, dpi))
    raw_name = str(spec.get("name") or "gmt_flow")
    fig_base = re.sub(r"[^\w\-]+", "_", raw_name).strip("_")[:60] or "gmt_flow"

    rank = {nid: (i, nid) for i, nid in enumerate(order_ids)}
    log = ctx["Log"]()
    status: dict[str, str] = {i: "pending" for i in order_ids}
    detail: dict[str, dict] = {}
    products: dict[str, dict] = {}
    t_job = time.time()
    job = time.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:4]
    jobdir = ctx["WORK"] / f"flow_{job}"
    jobdir.mkdir(parents=True, exist_ok=True)
    log.add(f"工作流: {raw_name}")
    log.add(f"目录: {jobdir}")

    figure_ids = [i for i in order_ids if _is_figure_layer(nodes[i]["mod"])]
    parent = {i: i for i in figure_ids}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for edge in edges:
        a, b = edge["from"], edge["to"]
        if a in parent and b in parent and edge["kind"] == "layer":
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
    comp_of: dict[str, str] = {}
    members: dict[str, list[str]] = {}
    for i in figure_ids:
        root = find(i)
        comp_of[i] = root
        members.setdefault(root, []).append(i)

    sid_of: dict[str, str] = {}
    super_ids: list[str] = []
    for i in order_ids:
        sid = "fig:" + comp_of[i] if i in comp_of else "proc:" + i
        sid_of[i] = sid
        if sid not in super_ids:
            super_ids.append(sid)
    super_edges, seen = [], set()
    for a, b in bare:
        sa, sb = sid_of[a], sid_of[b]
        if sa != sb and (sa, sb) not in seen:
            seen.add((sa, sb))
            super_edges.append((sa, sb))
    super_rank = {}
    for sid in super_ids:
        if sid.startswith("proc:"):
            super_rank[sid] = rank[sid[5:]]
        else:
            super_rank[sid] = min(rank[m] for m in members[sid[4:]])
    try:
        super_order = _topo(super_ids, super_edges, super_rank)
    except RuntimeError as e:
        return {"ok": False, "error": str(e), "log": str(e), "node_status": {}}

    def incoming(nid: str) -> list[dict]:
        return [e for e in edges if e["to"] == nid]

    figures = []
    fig_i = 0
    session_open = None
    current = None

    def close_session():
        nonlocal session_open
        if session_open and GMT:
            abandon_session(GMT, jobdir, ctx["gmt_env"](session_open))
            session_open = None

    def prep(nid: str) -> dict:
        n = nodes[nid]
        fields = _assemble_friendly(n["module"], n["fields"])
        fields = _apply_ports(n["mod"], fields, incoming(nid), products, nodes)
        if n["module"] in ("grdimage", "grdview", "grdcontour", "coast", "basemap"):
            if not (fields.get("opt_R") or "").strip() and (fields.get("infile_path") or "").strip():
                region = _grid_region(ctx, fields["infile_path"])
                if region:
                    fields["opt_R"] = region
                    fields["opt_R_on"] = "1"
        # subplot set/end 和 inset 不接受从上一层抄来的 -R/-J
        if _is_figure_layer(n["mod"]) and n["module"] not in ("subplot", "inset"):
            fields = _inherit_rj(fields, nid, {i: {"fields": _assembled_or_raw(nodes[i])} for i in nodes}, bare)
            # 继承时用已经组装过的上游字段：再走一遍已写入 opt 的节点
            if not (fields.get("opt_R") or "").strip() or not (fields.get("opt_J") or "").strip():
                anc = _ancestors({nid}, bare)
                for aid in order_ids:
                    if aid not in anc or aid == nid:
                        continue
                    src_fields = _assembled_or_raw(nodes[aid])
                    if not (fields.get("opt_R") or "").strip() and (src_fields.get("opt_R") or "").strip():
                        fields["opt_R"] = src_fields["opt_R"]
                        fields["opt_R_on"] = "1"
                    if not (fields.get("opt_J") or "").strip() and (src_fields.get("opt_J") or "").strip():
                        fields["opt_J"] = src_fields["opt_J"]
                        fields["opt_J_on"] = "1"
        return _resolve_cpt_fields(ctx, fields)

    try:
        for sid in super_order:
            if ctx.get("cancel") is not None and ctx["cancel"].is_set():
                raise RuntimeError("已停止")
            if sid.startswith("proc:"):
                nid = sid[5:]
                n = nodes[nid]
                name = n["module"]
                if name in SKIP_MODULES:
                    status[nid] = "skipped"
                    log.add(f"跳过 {name}：开图和收图由工作流自动完成")
                    continue
                current = nid
                fields = _ensure_outputs(name, prep(nid), jobdir, nid)
                fields["make_png"] = "0"
                fields["module"] = name
                status[nid] = "running"
                require_input_files(name, build_module_command(n["mod"], fields, {}, ctx["UPLOADS"], job)[0])
                log.add(f"— 运行 {name}")
                t0 = time.time()
                res = run_module(ctx, fields, {})
                log.add(res.get("log") or "")
                products[nid] = _collect_products(n["mod"], fields)
                status[nid] = "ok"
                detail[nid] = {"state": "ok", "seconds": round(time.time() - t0, 2), "argv": res.get("command")}
                if products[nid]:
                    log.add("产出: " + ", ".join(products[nid].values()))
                continue

            root = sid[4:]
            group = members[root]
            sub_edges = [(a, b) for a, b in bare if a in group and b in group]
            ordered = _topo(group, sub_edges, rank)
            fig_i += 1
            png_name = fig_base if fig_i == 1 else f"{fig_base}_{fig_i}"
            session = "flow_" + job + "_" + str(fig_i)
            session_open = session
            log.add(f"— 成图会话 {png_name}（{len(ordered)} 个模块，{dpi} dpi）")
            session_name = "figure_"+str(fig_i) if os.name=="nt" and _non_ascii(png_name) else png_name
            ctx["run_gmt"](["begin", session_name, "png,pdf", f"E{dpi}"], jobdir, log, session=session)
            if any(_non_ascii(json.dumps(nodes[i]["fields"], ensure_ascii=False)) for i in ordered):
                if cjk_env():
                    ctx["run_gmt"](cjk_font_args(), jobdir, log, session=session)
                else:
                    log.add("注意：没有找到中文字体文件，图上的中文可能画不出来")
            for nid in ordered:
                if ctx.get("cancel") is not None and ctx["cancel"].is_set():
                    raise RuntimeError("已停止")
                n = nodes[nid]
                name = n["module"]
                current = nid
                fields = prep(nid)
                args, _meta = build_module_command(n["mod"], fields, {}, ctx["UPLOADS"], job)
                require_input_files(name, args)
                log.add(f"— 图层 {name}")
                status[nid] = "running"
                t0 = time.time()
                ctx["run_gmt"]([name] + args, jobdir, log, session=session)
                status[nid] = "ok"
                products[nid] = {}
                detail[nid] = {"state": "ok", "seconds": round(time.time() - t0, 2), "argv": "gmt " + name + " " + " ".join(args)}
            ctx["run_gmt"](["end"], jobdir, log, session=session)
            session_open = None
            png_path = jobdir / f"{session_name}.png"
            pdf_path = jobdir / f"{session_name}.pdf"
            fig_dir = ctx["OUTPUT"] / "jobs" / job / png_name
            fig_dir.mkdir(parents=True, exist_ok=True)
            copied, copied_disk = {}, {}
            for ext, src in (("png", png_path), ("pdf", pdf_path)):
                if src.exists():
                    final = fig_dir / f"{png_name}.{ext}"
                    shutil.copy2(src, final)
                    copied[ext] = str(final)
                    copied_disk[ext] = str(final)
            if "png" not in copied and "pdf" not in copied:
                raise RuntimeError(f"成图结束但没有找到 {png_name}.png / .pdf")
            involved = _ancestors(set(group), bare)
            snap_nodes = []
            for nid in order_ids:
                if nid in involved and nid in raw_by_id:
                    snap_nodes.append(raw_by_id[nid])
            snap_edges = [e for e in (spec.get("edges") or []) if str(e.get("from") or e.get("src") or "") in involved and str(e.get("to") or e.get("dst") or "") in involved]
            figures.append({
                "id": f"{job}:{png_name}",
                "job_id": job,
                "name": raw_name if fig_i == 1 else f"{raw_name} {fig_i}",
                "dpi": dpi,
                "preview_only": bool(spec.get("preview")),
                "preview": copied.get("png") or copied.get("pdf"),
                "files": copied,
                "paths": copied_disk,
                "snapshot": {"version": 2, "name": raw_name if fig_i == 1 else f"{raw_name}_{fig_i}", "dpi": dpi, "nodes": snap_nodes, "edges": snap_edges},
                "engine": "workflow",
            })
    except Exception as e:
        close_session()
        cancelled = "已停止" in str(e)
        if current and status.get(current) not in ("ok", "skipped"):
            status[current] = "cancelled" if cancelled else "error"
        for nid in order_ids:
            if nid not in status or status[nid] == "running":
                status[nid] = "cancelled" if cancelled else status.get(nid, "pending")
            if status[nid] == "running":
                status[nid] = "cancelled" if cancelled else "error"
        log.add(("已停止" if cancelled else "失败: ") + str(e))
        return {
            "ok": False,
            "error": str(e),
            "log": log.text(),
            "node_status": status,
            "node_detail": detail,
            "figures": figures,
            "products": {k: next(iter(v.values()), None) for k, v in products.items() if v},
            "paths": (figures[-1].get("paths") if figures else {}) or {},
            "files": (figures[-1].get("files") if figures else {}) or {},
            "job": job,
            "elapsed": round(time.time() - t_job, 2),
            "cancelled": cancelled,
        }

    log.add("工作流完成")
    last = figures[-1] if figures else {}
    return {
        "ok": True,
        "error": None,
        "log": log.text(),
        "node_status": status,
        "node_detail": detail,
        "preview": last.get("preview"),
        "files": last.get("files") or {},
        "paths": last.get("paths") or {},
        "figures": figures,
        "products": {k: next(iter(v.values()), None) for k, v in products.items() if v},
        "job": job,
        "elapsed": round(time.time() - t_job, 2),
    }


def _bash_path(text: str) -> str:
    text = str(text).replace("\\", "/")
    if len(text) > 2 and text[1] == ":":
        text = "/" + text[0].lower() + text[2:]
    return text


def _qarg(text: str) -> str:
    return shlex.quote(str(text).replace("\\", "/"))


def workflow_script(ctx: dict, spec: dict, *, assets: Path | None = None) -> str:
    """生成与当前工作流一致的现代模式脚本，不调用绘图。"""
    catalog = ctx.get("catalog") or {}
    nodes_in = spec.get("nodes") or []
    if not nodes_in:
        return "#!/usr/bin/env bash\nset -euo pipefail\necho '工作流是空的' >&2\nexit 1\n"
    nodes: dict[str, dict] = {}
    order_ids: list[str] = []
    for idx, raw in enumerate(nodes_in):
        if not isinstance(raw, dict):
            continue
        nid = str(raw.get("id") or "").strip()
        name = str(raw.get("module") or "").strip()
        if not nid or not name or nid in nodes or name == "__quick__":
            continue
        mod = module_by_name(catalog, name)
        if not mod:
            return f"# 未知模块: {name}\n"
        nodes[nid] = {
            "id": nid, "module": name, "mod": mod,
            "fields": _coerce_fields(raw.get("fields")),
            "seq": raw.get("seq") if raw.get("seq") is not None else idx,
        }
        order_ids.append(nid)
    if not nodes:
        return "# 没有可运行的 GMT 模块\n"
    edges: list[dict] = []
    bare: list[tuple[str, str]] = []
    notes: list[str] = []
    for e in spec.get("edges") or []:
        if not isinstance(e, dict):
            continue
        a = str(e.get("from") or e.get("src") or "")
        b = str(e.get("to") or e.get("dst") or "")
        if a not in nodes or b not in nodes or a == b:
            continue
        edge = {
            "from": a, "to": b,
            "from_port": str(e.get("from_port") or ""),
            "to_port": str(e.get("to_port") or ""),
            "kind": str(e.get("kind") or ""),
        }
        if not edge["from_port"] or not edge["to_port"]:
            guessed = infer_edge(nodes[a]["mod"], nodes[b]["mod"])
            if not guessed:
                notes.append(f"# 连线 {nodes[a]['module']} → {nodes[b]['module']} 对不上端口，脚本里没有这条数据")
                continue
            edge.update(guessed)
        sp = _find_port(module_ports(nodes[a]["mod"])["out"], edge["from_port"])
        dp = _find_port(module_ports(nodes[b]["mod"])["in"], edge["to_port"])
        if not sp or not dp or sp["type"] != dp["type"]:
            notes.append(f"# 类型不一致，已忽略 {nodes[a]['module']} → {nodes[b]['module']}")
            continue
        if not edge["kind"]:
            edge["kind"] = "layer" if sp["type"] == "layer" else "data"
        edges.append(edge)
        bare.append((a, b))
    try:
        dpi = int(spec.get("dpi") or 160)
    except (TypeError, ValueError):
        dpi = 160
    dpi = max(72, min(600, dpi))
    raw_name = str(spec.get("name") or "gmt_flow")
    fig_base = re.sub(r"[^A-Za-z0-9_\-]+", "_", raw_name).strip("_")[:60] or "gmt_flow"
    rank = {nid: (i, nid) for i, nid in enumerate(order_ids)}
    figure_ids = [i for i in order_ids if _is_figure_layer(nodes[i]["mod"])]
    parent = {i: i for i in figure_ids}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for edge in edges:
        a, b = edge["from"], edge["to"]
        if a in parent and b in parent and edge["kind"] == "layer":
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
    comp_of: dict[str, str] = {}
    members: dict[str, list[str]] = {}
    for i in figure_ids:
        root = find(i)
        comp_of[i] = root
        members.setdefault(root, []).append(i)
    sid_of: dict[str, str] = {}
    super_ids: list[str] = []
    for i in order_ids:
        sid = "fig:" + comp_of[i] if i in comp_of else "proc:" + i
        sid_of[i] = sid
        if sid not in super_ids:
            super_ids.append(sid)
    super_edges, seen = [], set()
    for a, b in bare:
        sa, sb = sid_of[a], sid_of[b]
        if sa != sb and (sa, sb) not in seen:
            seen.add((sa, sb))
            super_edges.append((sa, sb))
    super_rank = {}
    for sid in super_ids:
        if sid.startswith("proc:"):
            super_rank[sid] = rank[sid[5:]]
        else:
            super_rank[sid] = min(rank[m] for m in members[sid[4:]])
    try:
        super_order = _topo(super_ids, super_edges, super_rank)
    except RuntimeError as exc:
        return "# " + str(exc) + "\n"
    products: dict[str, dict] = {}
    jobdir = Path("job")

    def incoming(nid: str) -> list[dict]:
        return [e for e in edges if e["to"] == nid]

    def prep(nid: str) -> dict:
        n = nodes[nid]
        fields = _assemble_friendly(n["module"], n["fields"])
        fields = _apply_ports(n["mod"], fields, incoming(nid), products, nodes)
        if n["module"] in ("grdimage", "grdview", "grdcontour", "coast", "basemap"):
            if not (fields.get("opt_R") or "").strip() and (fields.get("infile_path") or "").strip() and ctx.get("GMT"):
                region = _grid_region(ctx, fields["infile_path"])
                if region:
                    fields["opt_R"] = region
                    fields["opt_R_on"] = "1"
        # subplot set/end 和 inset 不接受从上一层抄来的 -R/-J
        if _is_figure_layer(n["mod"]) and n["module"] not in ("subplot", "inset"):
            fields = _inherit_rj(fields, nid, {i: {"fields": _assembled_or_raw(nodes[i])} for i in nodes}, bare)
            if not (fields.get("opt_R") or "").strip() or not (fields.get("opt_J") or "").strip():
                anc = _ancestors({nid}, bare)
                for aid in order_ids:
                    if aid not in anc or aid == nid:
                        continue
                    src_fields = _assembled_or_raw(nodes[aid])
                    if not (fields.get("opt_R") or "").strip() and (src_fields.get("opt_R") or "").strip():
                        fields["opt_R"] = src_fields["opt_R"]
                        fields["opt_R_on"] = "1"
                    if not (fields.get("opt_J") or "").strip() and (src_fields.get("opt_J") or "").strip():
                        fields["opt_J"] = src_fields["opt_J"]
                        fields["opt_J_on"] = "1"
        return _resolve_cpt_fields(ctx, fields)

    staged = {}
    generated = {}

    def emit(name: str, args: list[str], redir: str = "") -> str:
        prep, cooked, post = [], [], []

        def output(path):
            # 结果即使已存在也不能当作输入打包。下游读取本次生成的文件。
            if path.startswith("job/"):
                return path
            if path not in generated:
                ext = Path(path).suffix
                if not re.fullmatch(r"\.[A-Za-z0-9]+", ext):
                    ext = ".dat"
                generated[path] = f"job/out{len(generated)+1}{ext}"
            local = generated[path]
            if assets is None:
                post.append(f"cp -- {_qarg(local)} {_qarg(_bash_path(path))}")
            return local

        for arg in args:
            prefix = arg[:2] if re.match(r"^-[a-zA-Z].", arg) else ""
            body = arg[len(prefix):].replace("\\", "/")
            if name in _GRID_WRITERS and prefix == "-G":
                body = output(body)
            elif body in generated:
                body = generated[body]
            elif not body.startswith("job/") and classify_token(arg) == "infile" and (assets or _non_ascii(body)):
                if body not in staged:
                    suffix = Path(body).suffix
                    if not re.fullmatch(r"\.[A-Za-z0-9]+", suffix):
                        suffix = ".dat"
                    filename = f"in{len(staged)+1}{suffix}"
                    staged[body] = "job/" + filename
                    source = _qarg(_bash_path(body))
                    if assets:
                        shutil.copy2(body, assets / filename)
                        source = '"$HERE"/' + _qarg(assets.name + "/" + filename)
                    prep.append(f'cp -- {source} {_qarg(staged[body])}')
                body = staged[body]
            cooked.append(_qarg(prefix + body))
        command = " ".join(["gmt", name, *cooked])
        if name in {"mlconverter","x2sys_merge","sphdistance","fzblender","fzanalyzer","mgd77manage"}:
            # Reproduce desktop compatibility decisions, including the exact timescales.
            root = Path(ctx["ROOT"])
            sources = ["compat67.py"] + (["chron67.py"] if name=="mlconverter" else [])
            for source in sources:
                if assets:
                    shutil.copy2(root/source,assets/source)
                    prep.append('cp -- "$HERE"/'+_qarg(assets.name+"/"+source)+" job/"+source)
                else:
                    prep.append("cat > job/"+source+" <<'GMT_PY_END'\n"+(root/source).read_text(encoding="utf8")+"\nGMT_PY_END")
            command = " ".join(["python3","job/compat67.py",name,*cooked])
        if redir:
            command += " > " + _qarg(output(redir))
        return "\n".join(prep + [command] + post)

    problems: list[str] = []
    lines = [
        "#!/usr/bin/env bash",
        "set -euo pipefail",
        'export GMT_SESSION_NAME="g$$"',
        'HERE="$(cd "$(dirname "$0")" && pwd)"',
        'WORK="$HERE"',
        "if printf '%s' \"$HERE\" | LC_ALL=C grep -q '[^ -~]'; then",
        '  stage=/tmp',
        '  if [[ -d /c/Users/Public ]]; then stage=/c/Users/Public; fi',
        '  WORK="$(mktemp -d "$stage/gmt.XXXXXXXX")"',
        "fi",
        'mkdir -p "$WORK/job"',
        'cd "$WORK"',
        "# 当前工作流对应的 GMT 现代模式脚本。失败的节点会让脚本停住。",
        "# 目录名含非英文时，GMT 在 ASCII 工作目录里跑，结果再拷回脚本所在目录。",
        "# 运行前把捆绑的 gmt/bin 放进 PATH，并让 GMT_SHAREDIR 指向 gmt/share。",
    ]
    fonts = cjk_env()
    if fonts and not assets:
        lines += [
            "# 中文字体：GMT_USERDIR 里的 PSL_custom_fonts.txt 登记字体名，GS_LIB 里的 cidfmap 指向系统字体文件。",
            f'export GMT_USERDIR="${{GMT_USERDIR:-{_bash_path(fonts["GMT_USERDIR"])}}}"',
            f'export GS_LIB="{_bash_path(fonts["GS_LIB"])}${{GS_LIB:+:$GS_LIB}}"',
        ]
    lines.extend(notes)
    fig_i = 0
    for sid in super_order:
        if sid.startswith("proc:"):
            nid = sid[5:]
            n = nodes[nid]
            name = n["module"]
            if name in SKIP_MODULES:
                lines.append(f"# {name} 由 begin/end 代替，不单独写")
                continue
            try:
                fields = _ensure_outputs(name, prep(nid), jobdir, nid)
                fields["make_png"] = "0"
                args, _meta = build_module_command(n["mod"], fields, {}, ctx.get("UPLOADS") or Path("."), "preview")
            except Exception as exc:
                problems.append(f"{name}（{nid}）：{exc}")
                break
            redir = ""
            if str(fields.get("redirect_stdout", "")).lower() in ("1", "true", "on", "yes") and (fields.get("out_file") or "").strip():
                redir = str(fields["out_file"]).replace("\\", "/")
            lines.append(emit(name, args, redir))
            products[nid] = _collect_products(n["mod"], fields, assume=True)
            continue
        root = sid[4:]
        group = members[root]
        ordered = _topo(group, [(a, b) for a, b in bare if a in group and b in group], rank)
        fig_i += 1
        png_name = fig_base if fig_i == 1 else f"{fig_base}_{fig_i}"
        lines.append(f"gmt begin {png_name} png,pdf E{dpi}")
        if fonts and any(_non_ascii(json.dumps(nodes[i]["fields"], ensure_ascii=False)) for i in ordered):
            font_set = cjk_font_args()
            lines.append("  gmt set " + " ".join(f'"{a}"' if "," in a else a for a in font_set[1:]))
        for nid in ordered:
            n = nodes[nid]
            try:
                fields = prep(nid)
                args, _meta = build_module_command(n["mod"], fields, {}, ctx.get("UPLOADS") or Path("."), "preview")
            except Exception as exc:
                problems.append(f"{n['module']}（{nid}）：{exc}")
                break
            lines.extend("  " + line for line in emit(n["module"], args).splitlines())
            products[nid] = {}
        if problems:
            break
        lines.append("gmt end")
    lines.extend([
        'if [ "$WORK" != "$HERE" ]; then',
        '  mkdir -p "$HERE/job"',
        '  cp -R "$WORK/job/." "$HERE/job/"',
        '  for output in "$WORK"/*; do',
        '    if [[ -f "$output" ]]; then cp -- "$output" "$HERE/"; fi',
        '  done',
        'fi',
    ])
    if problems:
        fail = [
            "#!/usr/bin/env bash",
            "set -euo pipefail",
            "echo '脚本不能运行，这些节点缺少输入或参数：' >&2",
        ]
        for item in problems:
            fail.append("echo " + _qarg(item) + " >&2")
        fail.append("exit 1")
        return "\n".join(fail) + "\n"
    commands = [line for line in lines if line.strip() and not line.strip().startswith("#")]
    if not any(line.startswith("gmt ") or line.startswith("  gmt ") for line in commands):
        return "#!/usr/bin/env bash\nset -euo pipefail\necho '没有可写出的 GMT 命令' >&2\nexit 1\n"
    return "\n".join(lines) + "\n"
