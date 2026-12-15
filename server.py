#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GMT 绘图工具的执行层。

桌面软件是正式入口：双击 GMT绘图工具.exe，或 python desktop_app.py。
python server.py --http 才打开调试网页。不要把网页当成交付界面。
优先使用程序目录旁捆绑的 GMT（gmt/bin/gmt.exe），否则回退系统 GMT。
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import uuid
import webbrowser
from email.parser import BytesParser
from email.policy import default as email_default
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import gmt_modules_ext

# 打包成 exe（PyInstaller）时：界面从 _MEIPASS 读，输出写在 exe 旁边
if getattr(sys, "frozen", False):
    APP_DIR = Path(sys.executable).resolve().parent
    BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))
else:
    APP_DIR = Path(__file__).resolve().parent
    BUNDLE_DIR = APP_DIR
ROOT = APP_DIR
STATIC = BUNDLE_DIR / "static"
if not (STATIC / "index.html").exists() and (APP_DIR / "static" / "index.html").exists():
    STATIC = APP_DIR / "static"
OUTPUT = ROOT / "output"
UPLOADS = ROOT / "uploads"
WORK = ROOT / "work"
for _d in (OUTPUT, UPLOADS, WORK):
    _d.mkdir(exist_ok=True)

HOST = "127.0.0.1"
PORT = int(os.environ.get("GMT_GUI_PORT", "8765"))
DEMO_GRID = "@earth_relief_10m_g"

# 投影：代码 -> (说明, 需要的额外参数字段)
PROJECTIONS = {
    "N": {"label": "Robinson (-JN)", "needs": ["lon0"]},
    "M": {"label": "墨卡托 Mercator (-JM)", "needs": ["lon0"]},
    "Q": {"label": "等距圆柱 Equidistant cylindrical (-JQ)", "needs": ["lon0"]},
    "W": {"label": "Mollweide (-JW)", "needs": ["lon0"]},
    "H": {"label": "Hammer (-JH)", "needs": ["lon0"]},
    "I": {"label": "正弦 Sinusoidal (-JI)", "needs": ["lon0"]},
    "Kf": {"label": "Eckert IV (-JKf)", "needs": ["lon0"]},
    "Y": {"label": "圆柱等积 Cylindrical equal-area (-JY)", "needs": ["lon0", "lat0"]},
    "A": {"label": "Lambert 方位等积 (-JA)", "needs": ["lon0", "lat0"]},
    "G": {"label": "正射 Orthographic (-JG)", "needs": ["lon0", "lat0"]},
    "S": {"label": "立体 Stereographic (-JS)", "needs": ["lon0", "lat0"]},
    "L": {"label": "Lambert 等角圆锥 (-JL)", "needs": ["lon0", "lat0", "lat1", "lat2"]},
    "B": {"label": "Albers 等积圆锥 (-JB)", "needs": ["lon0", "lat0", "lat1", "lat2"]},
    "X": {"label": "线性/笛卡尔 Linear (-JX)", "needs": []},
}

LAST_PLOT: dict = {}
# 桌面「停止」置位后，正在跑的 GMT 子进程会被结束。网页路径不使用它。
CANCEL = threading.Event()
PLOT_LOCK = threading.Lock()
EXPORT_LOCK = threading.Lock()


# ------------------------------------------------------------------ GMT 查找
def find_gmt() -> str | None:
    """优先：捆绑 gmt/ → 环境变量 → PATH → 常见安装路径。"""
    bundled = ROOT / "gmt" / "bin" / ("gmt.exe" if os.name == "nt" else "gmt")
    if bundled.exists():
        return str(bundled)
    env = os.environ.get("GMT_BIN")
    if env and Path(env).exists():
        return env
    hit = shutil.which("gmt")
    if hit:
        return hit
    cands = []
    if os.name == "nt":
        cands += [r"c:\programs\gmt6\bin\gmt.exe", r"C:\Program Files\GMT6\bin\gmt.exe",
                  r"C:\Program Files (x86)\GMT6\bin\gmt.exe"]
    else:
        cands += ["/home/box/mamba/envs/gmt/bin/gmt", "/usr/local/gmt/bin/gmt", "/usr/local/bin/gmt"]
    for c in cands:
        if Path(c).exists():
            return c
    return None


GMT = find_gmt()
MODULE_CATALOG = gmt_modules_ext.load_catalog(ROOT)
PIPELINE: list = []


def gmt_root_from_bin(gmt_bin: str | None) -> Path | None:
    if not gmt_bin:
        return None
    p = Path(gmt_bin).resolve().parent  # bin
    root = p.parent
    if (root / "share" / "cpt").exists():
        return root
    return None


def gmt_env(session: str | None = None) -> dict:
    env = os.environ.copy()
    if GMT:
        bin_dir = str(Path(GMT).parent)
        env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
        root = gmt_root_from_bin(GMT)
        if root:
            share = root / "share"
            env["GMT_SHAREDIR"] = str(share)
            proj = share / "proj"
            if proj.exists():
                env["PROJ_LIB"] = str(proj)
            gdal = share / "GDAL_DATA"
            if gdal.exists():
                env["GDAL_DATA"] = str(gdal)
    env["PYTHONIOENCODING"] = "utf-8"
    gmt_modules_ext.apply_cjk_env(env)
    if not env.get("X2SYS_HOME"):
        # x2sys_* 没有 X2SYS_HOME 直接退出；目录须是纯 ASCII，GMT 打不开中文路径
        home = gmt_modules_ext._stage_root() / "x2sys"
        home.mkdir(parents=True, exist_ok=True)
        env["X2SYS_HOME"] = str(home)
    if session:
        env["GMT_SESSION_NAME"] = session
    else:
        env.pop("GMT_SESSION_NAME", None)
    return env


def q(a: str) -> str:
    return f'"{a}"' if re.search(r"\s", a) else a


class Log:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def add(self, s: str) -> None:
        if s:
            self.lines.append(s)

    def cmd(self, args: list[str]) -> None:
        shown = ["gmt" if a == GMT else a for a in args]
        self.add("> " + " ".join(q(a) for a in shown))

    def text(self) -> str:
        return "\n".join(self.lines)


END_TIMEOUT = 300


def run_gmt(args: list[str], cwd: Path, log: Log, session: str | None = None,
            capture_stdout_to: Path | None = None, check: bool = True,
            timeout: int = 1800) -> subprocess.CompletedProcess:
    """argv 直接交给 GMT，不用 shell。停止事件置位时结束子进程。"""
    staged_args, staged_cwd, stage_info = gmt_modules_ext.stage_call(list(args), Path(cwd))
    if stage_info:
        log.add("路径含非英文目录，已复制到 ASCII 工作目录再调用 GMT。对照见 path_map.txt")
    full = [GMT] + [str(a) for a in staged_args]
    log.cmd(full)
    cwd = staged_cwd
    if staged_args:
        try:
            notes = gmt_modules_ext.preflight(str(staged_args[0]), staged_args[1:], cwd, GMT, gmt_env(session))
        except RuntimeError:
            gmt_modules_ext.stage_finish(stage_info)
            raise
        for note in notes:
            log.add("注意：" + note)
    if args and args[0] == "end":
        timeout = min(timeout, END_TIMEOUT)
    stdout_fh = None
    try:
        if capture_stdout_to is not None:
            stdout_fh = open(capture_stdout_to, "wb")
            proc = subprocess.Popen(full, cwd=str(cwd), env=gmt_env(session), stdin=subprocess.DEVNULL, stdout=stdout_fh, stderr=subprocess.PIPE)
        else:
            proc = subprocess.Popen(full, cwd=str(cwd), env=gmt_env(session), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        box: dict = {}

        def _drain():
            box["out"], box["err"] = proc.communicate()

        reader = threading.Thread(target=_drain, daemon=True)
        reader.start()
        t0 = time.time()
        while proc.poll() is None:
            if CANCEL.is_set():
                gmt_modules_ext.kill_tree(proc)
                raise RuntimeError("已停止")
            if time.time() - t0 > timeout:
                gmt_modules_ext.kill_tree(proc)
                if args and args[0] == "end":
                    raise RuntimeError(
                        f"出图超过 {timeout} 秒仍未完成，已中止。最常见的原因是图上没有任何可见内容"
                        "（例如数据全在范围外、边界情况没画出东西），GMT 裁边时算不出边框，"
                        "改为生成整块画布大小的图片。请检查范围或加上 -B 边框后再试。")
                raise subprocess.TimeoutExpired(full, timeout)
            time.sleep(0.05)
        reader.join(timeout=30)
        out_b, err_b = box.get("out"), box.get("err")
    finally:
        if stdout_fh is not None:
            stdout_fh.close()
    out = "" if capture_stdout_to is not None else (out_b or b"").decode("utf-8", "replace").strip()
    err = (err_b or b"").decode("utf-8", "replace").strip()
    for block in (out, err):
        for line in block.splitlines():
            if "[NOTICE]" in line or "courtesy of" in line or line.strip().startswith("->"):
                continue
            log.add(line)
    gmt_modules_ext.stage_finish(stage_info)
    code, why, _kind = gmt_modules_ext.judge_result(str(args[0]) if args else "", proc.returncode, err)
    if check and code != 0:
        detail = why or (err or out)[:800]
        raise RuntimeError(
            f"GMT 命令失败 (exit {code}): " + " ".join(q(a) for a in (["gmt"] + [str(a) for a in args]))
            + (f"\n{detail}" if detail else "")
        )
    return subprocess.CompletedProcess(full, proc.returncode, out_b or b"", err_b or b"")


def gmt_version() -> str:
    if not GMT:
        return "未找到 GMT"
    try:
        p = subprocess.run([GMT, "--version"], capture_output=True, text=True, env=gmt_env(), timeout=30)
        return (p.stdout or p.stderr).strip()
    except Exception as e:
        return f"错误: {e}"


def gmt_sharedir() -> str:
    # 优先用捆绑的 share（与 exe 旁 gmt/ 一致）；否则询问 gmt，再回退
    bundled = ROOT / "gmt" / "share"
    if (bundled / "cpt").exists():
        return str(bundled)
    if not GMT:
        return ""
    try:
        p = subprocess.run([GMT, "--show-sharedir"], capture_output=True, text=True, env=gmt_env(), timeout=30)
        s = (p.stdout or "").strip()
        if s and (Path(s) / "cpt").exists():
            return s
    except Exception:
        pass
    root = gmt_root_from_bin(GMT)
    return str(root / "share") if root else ""


# ------------------------------------------------------------------ CPT 扫描
def list_cpts() -> list[dict]:
    """扫描 share/cpt，按目录分组。value 为传给 -C 的名字。"""
    share = gmt_sharedir()
    cpt_dir = Path(share) / "cpt" if share else None
    if not cpt_dir or not cpt_dir.exists():
        # 兜底：常见内置名
        return [{"group": "常用", "name": n, "value": n}
                for n in ["geo", "topo", "vik", "haxby", "polar", "roma", "batlow", "seis", "gray"]]
    items: list[dict] = []
    for f in sorted(cpt_dir.glob("*.cpt")):
        items.append({"group": "常用（根目录）", "name": f.stem, "value": f.stem})
    for d in sorted([p for p in cpt_dir.iterdir() if p.is_dir()], key=lambda p: p.name.lower()):
        for f in sorted(d.rglob("*.cpt")):
            rel = f.relative_to(cpt_dir).as_posix()
            val = rel[:-4] if rel.lower().endswith(".cpt") else rel
            items.append({"group": d.name, "name": f.stem, "value": val})
    return items


def cpt_allowed(name: str, catalog: list[dict] | None = None) -> bool:
    if not name or ".." in name or name.startswith("/") or "\\" in name:
        return False
    # 允许 catalog 中的值，或简单字母数字路径
    if not re.fullmatch(r"[A-Za-z0-9_./+\-]+", name):
        return False
    cat = catalog if catalog is not None else list_cpts()
    vals = {c["value"] for c in cat}
    return name in vals or True  # 扫描列表为准；未知但安全的名字也放行（用户自定义路径另论）


# ------------------------------------------------------------------ 小工具
NUM_RE = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def is_num(s: str) -> bool:
    return bool(NUM_RE.fullmatch(s.strip()))


def fmt(x: float) -> str:
    s = f"{x:.6f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def safe_name(name: str) -> str:
    name = Path(name.replace("\\", "/")).name
    name = re.sub(r"[^\w.\-]+", "_", name, flags=re.UNICODE)
    return name.strip("._") or "plot"


def has_non_ascii(s: str) -> bool:
    return any(ord(ch) > 127 for ch in s)


def parse_multipart(body: bytes, content_type: str) -> tuple[dict, dict]:
    msg = BytesParser(policy=email_default).parsebytes(
        b"Content-Type: " + content_type.encode("latin-1") + b"\r\nMIME-Version: 1.0\r\n\r\n" + body)
    fields: dict[str, str] = {}
    files: dict[str, tuple[str, bytes]] = {}
    if not msg.is_multipart():
        return fields, files
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        payload = part.get_payload(decode=True) or b""
        filename = part.get_filename()
        if filename:
            files[name] = (filename, payload)
        else:
            fields[name] = payload.decode("utf-8", errors="replace")
    return fields, files


def is_grid(path: str) -> bool:
    if path.startswith("@earth") or path.startswith("@"):
        return True
    p = subprocess.run([GMT, "grdinfo", path], capture_output=True, env=gmt_env(), timeout=120)
    return p.returncode == 0 and (b"n_columns" in (p.stdout + p.stderr) or Path(path).suffix.lower() in {".grd", ".nc", ".tif", ".tiff", ".nc4"})


def grid_region(path: str, cwd: Path, log: Log) -> tuple[float, float, float, float]:
    p = run_gmt(["grdinfo", path, "-C"], cwd, log)
    rows = [l for l in p.stdout.decode("utf-8", "replace").splitlines() if l.strip()]
    c = rows[-1].split("\t")
    return float(c[1]), float(c[2]), float(c[3]), float(c[4])


def xyz_extent(path: Path) -> tuple[float, float, float, float, int]:
    xs: list[float] = []
    ys: list[float] = []
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            s = line.strip()
            if not s or s[0] in "#>%":
                continue
            parts = re.split(r"[\s,;]+", s)
            if len(parts) < 3:
                continue
            try:
                x, y = float(parts[0]), float(parts[1])
                float(parts[2])
            except ValueError:
                continue
            xs.append(x)
            ys.append(y)
    if not xs:
        raise RuntimeError("XYZ 文件中没有读到数值行（需要至少 3 列：经度 纬度 数值）")
    return min(xs), max(xs), min(ys), max(ys), len(xs)


def find_cjk_font() -> str | None:
    cands: list[Path] = []
    if os.name == "nt":
        wf = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        cands += [wf / n for n in ("msyh.ttc", "simhei.ttf", "simsun.ttc")]
    cands += [
        ROOT / "fonts" / "NotoSansCJKsc-Regular.ttf",
        Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
        Path("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc"),
    ]
    for c in cands:
        if c.exists():
            return str(c)
    return None


def render_cjk_text(text: str, out_png: Path, px: int = 90) -> tuple[bool, float]:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return False, 1.0
    fp = find_cjk_font()
    if not fp:
        return False, 1.0
    font = ImageFont.truetype(fp, size=px)
    bb = font.getbbox(text)
    pad = int(px * 0.18)
    w = bb[2] - bb[0] + 2 * pad
    h = bb[3] - bb[1] + 2 * pad
    im = Image.new("RGB", (max(w, 1), max(h, 1)), "white")
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), text, font=font, fill=(15, 15, 15))
    im.save(out_png)
    return True, w / max(h, 1)


def flag(fields: dict, key: str, default: str = "0") -> bool:
    return str(fields.get(key, default)).lower() in ("1", "true", "on", "yes")


def build_J(fields: dict, west: float, east: float, south: float, north: float) -> str:
    proj = fields.get("proj", "N").strip() or "N"
    if proj not in PROJECTIONS:
        raise RuntimeError(f"不支持的投影: {proj}")
    width = fields.get("width", "").strip() or "15"
    if not is_num(width) or float(width) <= 0:
        raise RuntimeError("图宽不是正数")
    lon0 = fields.get("lon0", "").strip()
    lat0 = fields.get("lat0", "").strip()
    lat1 = fields.get("lat1", "").strip()
    lat2 = fields.get("lat2", "").strip()
    for label, v in (("中央经线", lon0), ("中央纬线", lat0), ("标准纬线1", lat1), ("标准纬线2", lat2)):
        if v and not is_num(v):
            raise RuntimeError(f"{label}不是数字")
    clon = lon0 or fmt((west + east) / 2 if east - west < 360 else 0)
    clat = lat0 or fmt((south + north) / 2)
    if proj == "X":
        return f"-JX{width}c"
    if proj == "M":
        return f"-JM{clon}/{width}c" if lon0 else f"-JM{width}c"
    if proj in ("N", "Q", "W", "H", "I"):
        return f"-J{proj}{clon}/{width}c"
    if proj == "Kf":
        return f"-JKf{clon}/{width}c"
    if proj == "Y":
        return f"-JY{clon}/{clat}/{width}c"
    if proj in ("A", "G", "S"):
        return f"-J{proj}{clon}/{clat}/{width}c"
    if proj in ("L", "B"):
        la1 = lat1 or fmt(south + (north - south) * 0.25)
        la2 = lat2 or fmt(south + (north - south) * 0.75)
        return f"-J{proj}{clon}/{clat}/{la1}/{la2}/{width}c"
    raise RuntimeError(f"投影未实现: {proj}")


def build_plot(fields: dict, files: dict) -> dict:
    log = Log()
    t0 = time.time()
    if not GMT:
        raise RuntimeError("未找到 gmt 可执行文件。请确认程序目录下有 gmt\\bin\\gmt.exe，或安装系统 GMT。")

    job = time.strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:4]
    jobdir = WORK / job
    jobdir.mkdir(parents=True, exist_ok=True)
    session = "gui_" + job

    source = fields.get("source", "demo")
    if source == "demo":
        data = DEMO_GRID
    elif source == "upload":
        if "file" not in files or not files["file"][1]:
            raise RuntimeError("请选择要上传的数据文件。")
        fname, payload = files["file"]
        dest = UPLOADS / f"{job}_{safe_name(fname)}"
        dest.write_bytes(payload)
        data = str(dest)
    else:
        p = fields.get("path", "").strip().strip('"').strip("'")
        if not p:
            raise RuntimeError("请填写本机数据路径。")
        if not Path(p).is_absolute() and not p.startswith("@") and (ROOT / p).exists():
            p = str((ROOT / p).resolve())
        if not Path(p).exists() and not p.startswith("@"):
            raise RuntimeError(f"找不到数据文件: {p}")
        data = p

    kind = fields.get("kind", "auto")
    if kind not in ("grid", "xyz"):
        kind = "grid" if is_grid(data) else "xyz"
    log.add(f"数据: {data}")
    log.add(f"类型: {'网格 grid' if kind == 'grid' else 'XYZ 散点'}")
    log.add(f"GMT: {GMT}")

    rvals = [fields.get(k, "").strip() for k in ("west", "east", "south", "north")]
    user_region = all(rvals)
    if any(rvals) and not user_region:
        raise RuntimeError("区域范围 -R 需要四个值都填写，或全部留空（自动）。")
    if user_region:
        for v in rvals:
            if not is_num(v):
                raise RuntimeError(f"区域范围不是数字: {v}")
        west, east, south, north = (float(v) for v in rvals)

    spacing = fields.get("spacing", "").strip() or "0.1"
    if not is_num(spacing) or float(spacing) <= 0:
        raise RuntimeError(f"XYZ 网格间距不合法: {spacing}")
    xyz_method = fields.get("xyz_method", "blockmedian").strip() or "blockmedian"
    if xyz_method not in ("blockmedian", "blockmean", "blockmode"):
        raise RuntimeError("XYZ 网格化方法只能是 blockmedian / blockmean / blockmode")

    if kind == "xyz":
        xmin, xmax, ymin, ymax, npts = xyz_extent(Path(data))
        log.add(f"XYZ 点数: {npts}; 范围 {fmt(xmin)}/{fmt(xmax)}/{fmt(ymin)}/{fmt(ymax)}")
        if not user_region:
            west, east, south, north = xmin, xmax, ymin, ymax
            pad_x = float(spacing)
            pad_y = float(spacing)
            west -= pad_x; east += pad_x; south -= pad_y; north += pad_y
        region = "/".join(fmt(v) for v in (west, east, south, north))
        nx = (east - west) / float(spacing)
        ny = (north - south) / float(spacing)
        if nx * ny > 4e6:
            raise RuntimeError(f"网格间距 {spacing} 太细（约 {int(nx)}×{int(ny)} 节点），请加大间距。")
        bm = jobdir / "block.xyz"
        grid = jobdir / "xyz_grid.nc"
        run_gmt([xyz_method, data, f"-R{region}", f"-I{spacing}"], jobdir, log, capture_stdout_to=bm)
        run_gmt(["surface", bm.name, f"-R{region}", f"-I{spacing}", f"-G{grid.name}"], jobdir, log)
        plot_grid = grid.name
    else:
        plot_grid = data
        if not user_region:
            west, east, south, north = grid_region(data, jobdir, log)
            log.add(f"网格范围: {fmt(west)}/{fmt(east)}/{fmt(south)}/{fmt(north)}")
        region = "/".join(fmt(v) for v in (west, east, south, north))

    if not (east > west and north > south):
        raise RuntimeError("区域范围不合法：需要 东 > 西 且 北 > 南。")

    proj = fields.get("proj", "N").strip() or "N"
    if proj == "M" and (north >= 90 or south <= -90):
        south = max(south, -85.0)
        north = min(north, 85.0)
        region = "/".join(fmt(v) for v in (west, east, south, north))
        log.add(f"提示: 墨卡托投影不能包含极点，纬度已截到 {fmt(south)}/{fmt(north)}。")

    J = build_J(fields, west, east, south, north)

    cpt = fields.get("cpt", "geo").strip() or "geo"
    if not re.fullmatch(r"[A-Za-z0-9_./+\-]+", cpt) or ".." in cpt:
        raise RuntimeError(f"色标名不合法: {cpt}")
    continuous = flag(fields, "continuous", "1")
    reverse = flag(fields, "reverse", "0")
    zmin, zmax = fields.get("zmin", "").strip(), fields.get("zmax", "").strip()
    cpt_args = ["grd2cpt", plot_grid, f"-C{cpt}", f"-R{region}"]
    if reverse:
        cpt_args.append("-I")
    if continuous:
        cpt_args.append("-Z")
    if zmin or zmax:
        if not (is_num(zmin) and is_num(zmax)):
            raise RuntimeError("色标范围需要同时填写最小值和最大值（数字）。")
        cpt_args.append(f"-L{zmin}/{zmax}")
    run_gmt(cpt_args, jobdir, log, capture_stdout_to=jobdir / "colors.cpt")
    if (jobdir / "colors.cpt").stat().st_size == 0:
        raise RuntimeError("生成色标失败（colors.cpt 为空）")

    coast = flag(fields, "coast", "1")
    borders = flag(fields, "borders", "0")
    shade = flag(fields, "shade", "0")
    colorbar = flag(fields, "colorbar", "1")
    coast_res = fields.get("coast_res", "l").strip() or "l"
    if coast_res not in ("c", "l", "i", "h", "f"):
        coast_res = "l"
    frame = fields.get("frame", "af").strip() or "af"
    if not re.fullmatch(r"[\w./+\-]*", frame):
        raise RuntimeError("刻度设置含非法字符")
    unit = fields.get("unit", "").strip()
    title = fields.get("title", "").strip()
    dpi = fields.get("dpi", "").strip() or "200"
    if not is_num(dpi):
        dpi = "200"
    dpi = str(int(max(50, min(1200, float(dpi)))))

    formats: list[str] = []
    if flag(fields, "fmt_png", "1"):
        formats.append("png")
    if flag(fields, "fmt_pdf", "0"):
        formats.append("pdf")
    if not formats:
        formats = ["png"]

    outname = safe_name(fields.get("outname", "").strip() or f"gmt_plot_{job}")
    outname = re.sub(r"\.(png|pdf)$", "", outname, flags=re.I)

    notes: list[str] = []
    cjk_title = bool(title) and has_non_ascii(title)
    cjk_unit = bool(unit) and has_non_ascii(unit)
    title_img = None
    title_aspect = 1.0
    if cjk_title:
        ok, title_aspect = render_cjk_text(title, jobdir / "title_cjk.png")
        if ok:
            title_img = "title_cjk.png"
            notes.append("标题含中文：已用 Pillow 渲染成图片后用 gmt image 放置。")
        else:
            notes.append("标题含中文，但没有可用的中文字体/Pillow，标题未绘制。")
    unit_img = None
    if cjk_unit:
        ok, unit_aspect = render_cjk_text(unit, jobdir / "unit_cjk.png", px=70)
        if ok:
            unit_img = "unit_cjk.png"
            notes.append("色标单位含中文：用图片放到色标下方。")
        else:
            notes.append("色标单位含中文，但没有可用中文字体，单位未绘制。")

    # 叠加：等值线
    do_contour = flag(fields, "contour", "0")
    contour_int = fields.get("contour_int", "").strip() or "auto"
    contour_annot = fields.get("contour_annot", "").strip() or ""
    contour_pen = fields.get("contour_pen", "").strip() or "0.4p,black"

    # 叠加：点/线
    do_overlay = flag(fields, "overlay", "0")
    overlay_path = fields.get("overlay_path", "").strip().strip('"').strip("'")
    if do_overlay and "overlay_file" in files and files["overlay_file"][1]:
        ofname, opayload = files["overlay_file"]
        odest = UPLOADS / f"{job}_ov_{safe_name(ofname)}"
        odest.write_bytes(opayload)
        overlay_path = str(odest)
    if do_overlay and overlay_path:
        if not Path(overlay_path).is_absolute() and (ROOT / overlay_path).exists():
            overlay_path = str((ROOT / overlay_path).resolve())
        if not Path(overlay_path).exists():
            raise RuntimeError(f"叠加文件不存在: {overlay_path}")
    elif do_overlay:
        raise RuntimeError("启用了点/线叠加，请填写叠加文件路径或上传文件。")

    ov_style = fields.get("overlay_style", "points").strip() or "points"
    ov_symbol = fields.get("overlay_symbol", "c").strip() or "c"
    if not re.fullmatch(r"[a-zA-Z+\-]", ov_symbol):
        ov_symbol = "c"
    ov_size = fields.get("overlay_size", "").strip() or "0.15"
    if not is_num(ov_size) or float(ov_size) <= 0:
        raise RuntimeError("符号大小不合法")
    ov_pen = fields.get("overlay_pen", "").strip() or "0.6p,red"
    ov_fill = fields.get("overlay_fill", "").strip() or "red"
    ov_legend = fields.get("overlay_legend", "").strip()

    # 文字标注：每行 lon lat 文本
    labels_raw = fields.get("labels", "").strip()
    do_legend = flag(fields, "legend", "0")

    fmt_list = ",".join(f + ("+E" + dpi if f == "png" else "") for f in formats)
    width = float(fields.get("width", "15") or "15")

    plot_cmds: list[list[str]] = []
    img = ["grdimage", plot_grid, f"-R{region}", J, "-Ccolors.cpt"]
    if shade:
        img.append("-I+d")
    img.append(f"-B{frame}")
    if title and not cjk_title:
        if "+" in title:
            title = title.replace("+", " ")
            notes.append("标题中的 + 已替换为空格（GMT -B+t 用 + 作修饰符）。")
        img.append(f"-B+t{title}")
    plot_cmds.append(img)

    if coast or borders:
        c = ["coast", f"-D{coast_res}"]
        if coast:
            c.append("-W0.6p,black")
        if borders:
            c.append("-N1/0.4p,gray30")
        plot_cmds.append(c)

    if do_contour:
        if contour_int != "auto" and not is_num(contour_int):
            raise RuntimeError("等值线间隔必须是数字或 auto")
        if not re.fullmatch(r"[0-9A-Za-z.,@/+\-]+", contour_pen):
            raise RuntimeError("等值线画笔含非法字符")
        if contour_int == "auto":
            cc = ["grdcontour", plot_grid, "-Ccolors.cpt", f"-W{contour_pen}"]
        else:
            cc = ["grdcontour", plot_grid, f"-C{contour_int}", f"-W{contour_pen}"]
            ann = contour_annot if (contour_annot and is_num(contour_annot)) else contour_int
            cc.insert(3, f"-A{ann}+f7p")
        plot_cmds.append(cc)

    legend_lines: list[str] = []
    if do_overlay and overlay_path:
        if ov_style == "lines":
            pc = ["plot", overlay_path, f"-W{ov_pen}"]
        else:
            pc = ["plot", overlay_path, f"-S{ov_symbol}{ov_size}c", f"-G{ov_fill}", f"-W{ov_pen}"]
        if ov_legend:
            pc.append(f"-l{ov_legend}")
            legend_lines.append(ov_legend)
        plot_cmds.append(pc)

    if labels_raw:
        lab_file = jobdir / "labels.txt"
        out_lines = []
        for line in labels_raw.splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = s.split(None, 2)
            if len(parts) < 3:
                raise RuntimeError(f"文字标注格式应为：经度 纬度 文本，有问题的行: {s}")
            if not (is_num(parts[0]) and is_num(parts[1])):
                raise RuntimeError(f"文字标注经纬度不是数字: {s}")
            # GMT text: x y text
            txt = parts[2].replace("\t", " ")
            out_lines.append(f"{parts[0]} {parts[1]} {txt}")
        if out_lines:
            lab_file.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
            plot_cmds.append(["text", lab_file.name, "-F+f9p,Helvetica,black+jML", "-D0.15c/0"])

    if colorbar:
        cb = ["colorbar", "-Ccolors.cpt", "-DJBC+w60%+h+o0/0.9c"]
        cb.append(f"-Baf+l{unit}" if (unit and not cjk_unit) else "-Baf")
        plot_cmds.append(cb)
        if unit_img:
            plot_cmds.append(["image", unit_img, "-DjBC+w3.0c+o0/-3.0c"])

    if do_legend and legend_lines:
        # 现代模式：若 plot 用了 -l，gmt legend 可自动收集；再显式放一个
        plot_cmds.append(["legend", "-DjTR+w3.5c+o0.2c", "-F+p0.4p+gwhite@20"])

    if title_img:
        th_cm = 0.75
        tw = min(width * 0.9, th_cm * title_aspect)
        plot_cmds.append(["image", title_img, f"-DjTC+w{tw:.2f}c+o0/-0.9c"])

    results: dict[str, Path] = {}
    script_lines = [f"gmt begin {outname} {fmt_list}"]
    script_lines.append("gmt set MAP_FRAME_TYPE plain FONT_TITLE 16p,Helvetica-Bold FONT_ANNOT_PRIMARY 9p FONT_LABEL 10p")
    script_lines += [" ".join(q(a) for a in (["gmt"] + c)) for c in plot_cmds]
    script_lines.append("gmt end")
    (jobdir / "plot_script.sh").write_text("\n".join(script_lines) + "\n", encoding="utf-8")
    log.add("--- 等效 GMT 脚本 ---")
    for l in script_lines:
        log.add(l)
    log.add("--- 实际执行 ---")

    try:
        run_gmt(["begin", outname, fmt_list], jobdir, log, session=session)
        run_gmt(["set", "MAP_FRAME_TYPE", "plain", "FONT_TITLE", "16p,Helvetica-Bold",
                 "FONT_ANNOT_PRIMARY", "9p", "FONT_LABEL", "10p"], jobdir, log, session=session)
        for c in plot_cmds:
            run_gmt(c, jobdir, log, session=session)
        run_gmt(["end"], jobdir, log, session=session)
    except Exception:
        gmt_modules_ext.abandon_session(GMT, jobdir, gmt_env(session))
        raise

    for ext in formats:
        produced = jobdir / f"{outname}.{ext}"
        if not produced.exists():
            raise RuntimeError(f"没有生成 {ext.upper()} 文件，见日志。")
        final = OUTPUT / f"{outname}.{ext}"
        shutil.copy2(produced, final)
        shutil.copy2(jobdir / "plot_script.sh", OUTPUT / f"{outname}_gmt_script.txt")
        results[ext] = final

    for n in notes:
        log.add("注意: " + n)
    log.add(f"耗时 {time.time() - t0:.1f} s")

    preview = None
    if "png" in results:
        preview = results["png"].name
    elif "pdf" in results:
        pv = pdf_to_png(results["pdf"])
        if pv:
            preview = pv.name

    global LAST_PLOT
    LAST_PLOT = {
        "files": {k: str(v) for k, v in results.items()},
        "names": {k: v.name for k, v in results.items()},
        "outname": outname,
        "gmt": GMT,
        "cpt": cpt,
        "kind": kind,
        "region": region,
        "projection": J,
    }

    return {
        "ok": True,
        "preview": f"/output/{urllib.parse.quote(preview)}" if preview else None,
        "files": {k: f"/output/{urllib.parse.quote(v.name)}" for k, v in results.items()},
        "paths": {k: str(v) for k, v in results.items()},
        "script": "\n".join(script_lines),
        "log": log.text(),
        "kind": kind,
        "region": region,
        "projection": J,
        "cpt": cpt,
        "gmt": GMT,
    }


def pdf_to_png(pdf: Path) -> Path | None:
    exe = shutil.which("pdftoppm")
    if not exe:
        return None
    out = OUTPUT / (pdf.stem + "_preview")
    subprocess.run([exe, "-png", "-r", "110", "-singlefile", str(pdf), str(out)], capture_output=True)
    f = Path(str(out) + ".png")
    return f if f.exists() else None


def native_save_dialog(default_name: str, filetypes: list[tuple[str, str]], defaultext: str) -> str | None:
    """Windows 原生另存为对话框（tkinter）。在独立线程里跑时用 after 保证主循环。"""
    result: dict[str, str | None] = {"path": None}
    error: dict[str, str] = {}

    def _run():
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            try:
                root.attributes("-topmost", True)
            except Exception:
                pass
            root.update()
            path = filedialog.asksaveasfilename(
                parent=root,
                title="导出图件",
                initialfile=default_name,
                defaultextension=defaultext,
                filetypes=filetypes + [("所有文件", "*.*")],
            )
            result["path"] = path or None
            root.destroy()
        except Exception as e:
            error["msg"] = str(e)

    # tk 在部分环境下需在主线程；这里用专用锁串行化，并在当前线程直接跑
    with EXPORT_LOCK:
        _run()
    if error:
        raise RuntimeError("无法打开另存为对话框: " + error["msg"])
    return result["path"]


def do_export(fmt_: str, dest: str | None = None) -> dict:
    if fmt_ not in ("png", "pdf"):
        raise RuntimeError("格式只能是 png 或 pdf")
    if not LAST_PLOT or fmt_ not in LAST_PLOT.get("files", {}):
        raise RuntimeError(f"还没有可导出的 {fmt_.upper()}。请先出图，并勾选生成 {fmt_.upper()}。")
    src = Path(LAST_PLOT["files"][fmt_])
    if not src.exists():
        raise RuntimeError(f"源文件已不存在: {src}")
    default_name = LAST_PLOT.get("names", {}).get(fmt_, src.name)
    if dest:
        target = Path(dest)
        if target.is_dir():
            target = target / default_name
    else:
        ftypes = [("PNG 图像", "*.png")] if fmt_ == "png" else [("PDF 文档", "*.pdf")]
        chosen = native_save_dialog(default_name, ftypes, "." + fmt_)
        if not chosen:
            return {"ok": False, "cancelled": True, "error": "用户取消了保存"}
        target = Path(chosen)
        if target.suffix.lower() != "." + fmt_:
            target = target.with_suffix("." + fmt_)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, target)
    return {"ok": True, "format": fmt_, "path": str(target), "source": str(src)}


# ------------------------------------------------------------------ HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "GMTPlotGUI/0.2"

    def log_message(self, fmt_, *args):
        sys.stderr.write("[http] " + (fmt_ % args) + "\n")

    def send_bytes(self, data: bytes, ctype: str, code: int = 200, extra_headers: dict | None = None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, obj, code: int = 200):
        self.send_bytes(json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                        "application/json; charset=utf-8", code)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(u.path)
        qs = urllib.parse.parse_qs(u.query)
        if path in ("/", "/index.html"):
            return self.send_bytes((STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
        if path.startswith("/static/"):
            rel = urllib.parse.unquote(path[len("/static/"):]).replace("\\", "/").lstrip("/")
            if not rel or ".." in rel.split("/"):
                return self.send_bytes(b"not found", "text/plain", 404)
            f = (STATIC / rel).resolve()
            root_static = STATIC.resolve()
            if root_static != f and root_static not in f.parents:
                return self.send_bytes(b"not found", "text/plain", 404)
            if f.is_file():
                ctype = {
                    ".png": "image/png",
                    ".jpg": "image/jpeg",
                    ".jpeg": "image/jpeg",
                    ".svg": "image/svg+xml",
                    ".ico": "image/x-icon",
                    ".css": "text/css; charset=utf-8",
                    ".js": "text/javascript; charset=utf-8",
                    ".json": "application/json; charset=utf-8",
                }.get(f.suffix.lower(), "application/octet-stream")
                return self.send_bytes(f.read_bytes(), ctype)
            return self.send_bytes(b"not found", "text/plain", 404)
        if path == "/api/catalog":
            # slim payload already on disk
            data = json.dumps(MODULE_CATALOG, ensure_ascii=False).encode("utf-8")
            return self.send_bytes(data, "application/json; charset=utf-8")
        if path == "/api/module":
            qs = urllib.parse.parse_qs(u.query)
            name = (qs.get("name") or [""])[0]
            mod = gmt_modules_ext.module_by_name(MODULE_CATALOG, name)
            if not mod:
                return self.send_json({"ok": False, "error": "unknown module"}, 404)
            return self.send_json({"ok": True, "module": mod})
        if path == "/api/info":
            samples = sorted(p.name for p in (ROOT / "sample").glob("*")) if (ROOT / "sample").exists() else []
            cpts = list_cpts()
            bundled = (ROOT / "gmt" / "bin" / ("gmt.exe" if os.name == "nt" else "gmt")).exists()
            return self.send_json({
                "gmt": GMT,
                "version": gmt_version(),
                "sharedir": gmt_sharedir(),
                "bundled": bundled,
                "os": os.name,
                "output": str(OUTPUT),
                "cjk_font": find_cjk_font(),
                "samples": samples,
                "root": str(ROOT),
                "cpts": cpts,
                "cpt_count": len(cpts),
                "projections": {k: v["label"] for k, v in PROJECTIONS.items()},
                                   "module_count": MODULE_CATALOG.get("module_count", 0),
                                   "pipeline": PIPELINE[-10:],
                "last_plot": {k: LAST_PLOT.get(k) for k in ("names", "files", "cpt", "gmt")} if LAST_PLOT else None,
            })
        if path.startswith("/output/"):
            f = OUTPUT / Path(path[len("/output/"):]).name
            if f.is_file():
                ctype = {"png": "image/png", "pdf": "application/pdf", "txt": "text/plain; charset=utf-8"}.get(
                    f.suffix[1:].lower(), "application/octet-stream")
                headers = {}
                if qs.get("download"):
                    headers["Content-Disposition"] = f'attachment; filename="{f.name}"'
                return self.send_bytes(f.read_bytes(), ctype, extra_headers=headers)
            return self.send_bytes(b"not found", "text/plain", 404)
        self.send_bytes(b"not found", "text/plain", 404)

    def do_POST(self):
        global LAST_PLOT
        u = urllib.parse.urlparse(self.path)
        length = int(self.headers.get("Content-Length", "0"))
        if length > 500 * 1024 * 1024:
            return self.send_json({"ok": False, "error": "文件太大（>500 MB），请改用“本机路径”。"})
        body = self.rfile.read(length)
        ctype = self.headers.get("Content-Type", "")
        try:
            if ctype.startswith("multipart/form-data"):
                fields, files = parse_multipart(body, ctype)
            else:
                fields = json.loads(body.decode("utf-8") or "{}")
                files = {}
        except Exception as e:
            return self.send_json({"ok": False, "error": f"无法解析请求: {e}"}, 400)

        if u.path == "/api/upload":
            try:
                if not files:
                    return self.send_json({"ok": False, "error": "没有收到文件"})
                fname, payload = next(iter(files.values()))
                dest = UPLOADS / f"{time.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}_{safe_name(fname)}"
                dest.write_bytes(payload)
                return self.send_json({"ok": True, "path": str(dest), "name": dest.name})
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)})

        if u.path == "/api/workflow":
            try:
                ctx = {
                    "GMT": GMT,
                    "gmt_env": gmt_env,
                    "ROOT": ROOT,
                    "OUTPUT": OUTPUT,
                    "UPLOADS": UPLOADS,
                    "WORK": WORK,
                    "Log": Log,
                    "run_gmt": run_gmt,
                    "catalog": MODULE_CATALOG,
                    "PIPELINE": PIPELINE,
                }
                with PLOT_LOCK:
                    res = gmt_modules_ext.run_workflow(ctx, fields)
                    PIPELINE[:] = ctx.get("PIPELINE", PIPELINE)
                    paths = res.get("paths") or {}
                    if paths.get("png") or paths.get("pdf"):
                        LAST_PLOT = {
                            "files": {k: paths[k] for k in ("png", "pdf") if paths.get(k)},
                            "names": {k: Path(paths[k]).name for k in ("png", "pdf") if paths.get(k)},
                            "outname": fields.get("name") or "workflow",
                            "gmt": GMT,
                        }
                return self.send_json(res)
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)})

        if u.path == "/api/module_run":
            try:
                ctx = {
                    "GMT": GMT,
                    "gmt_env": gmt_env,
                    "ROOT": ROOT,
                    "OUTPUT": OUTPUT,
                    "UPLOADS": UPLOADS,
                    "WORK": WORK,
                    "Log": Log,
                    "run_gmt": run_gmt,
                    "catalog": MODULE_CATALOG,
                    "PIPELINE": PIPELINE,
                }
                with PLOT_LOCK:
                    res = gmt_modules_ext.run_module(ctx, fields, files)
                    # persist pipeline back
                    PIPELINE[:] = ctx.get("PIPELINE", PIPELINE)
                    if res.get("paths"):
                        LAST_PLOT = {
                            "files": {k: v for k, v in res.get("paths", {}).items() if k in ("png", "pdf")},
                            "names": {k: Path(v).name for k, v in res.get("paths", {}).items() if k in ("png", "pdf")},
                            "outname": fields.get("png_name") or res.get("module"),
                            "gmt": GMT,
                        }
                        # map files keys to paths for export
                        LAST_PLOT["files"] = {k: res["paths"][k] for k in res.get("paths", {}) if k in ("png", "pdf")}
                return self.send_json(res)
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)})
        if u.path == "/api/plot":
            try:
                with PLOT_LOCK:
                    res = build_plot(fields, files)
                return self.send_json(res)
            except subprocess.TimeoutExpired:
                return self.send_json({"ok": False, "error": "GMT 运行超时。"})
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)})

        if u.path == "/api/export":
            try:
                fmt_ = (fields.get("format") or "png").lower()
                dest = fields.get("dest")  # 可选：测试时直接指定路径，跳过对话框
                with PLOT_LOCK:
                    res = do_export(fmt_, dest=dest)
                return self.send_json(res)
            except Exception as e:
                return self.send_json({"ok": False, "error": str(e)})

        return self.send_json({"ok": False, "error": "unknown endpoint"}, 404)


def main():
    # 桌面窗口是正式用法。--http 才在本机开网页，供调试。
    if "--http" in sys.argv:
        serve_http()
        return
    from desktop_app import run as run_desktop
    raise SystemExit(run_desktop())


def serve_http():
    print("GMT 绘图工具")
    print(f"GMT: {GMT}   版本: {gmt_version()}")
    print(f"SHAREDIR: {gmt_sharedir()}")
    print(f"CPT 数量: {len(list_cpts())}")
    print(f"程序目录: {ROOT}")
    port = PORT
    httpd = None
    for i in range(10):
        try:
            httpd = ThreadingHTTPServer((HOST, port), Handler)
            break
        except OSError:
            port += 1
    if httpd is None:
        print("端口都被占用，无法启动。")
        sys.exit(1)
    url = f"http://{HOST}:{port}/"
    print(f"调试网页: {url}")
    if "--no-browser" not in sys.argv:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")


if __name__ == "__main__":
    main()
