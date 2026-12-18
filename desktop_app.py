#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GMT 绘图桌面工作台。双击运行，不打开浏览器。"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
import traceback
import uuid
from pathlib import Path

import cpt_colors
import gmt_icons
import gmt_modules_ext
import gmt_semantics
import param_guide
import server
from PyQt5.QtCore import QByteArray, QMimeData, QPoint, QPointF, QRectF, QSize, Qt, QThread, QTimer, QUrl, pyqtSignal
from PyQt5.QtGui import (
    QColor, QDesktopServices, QFont, QIcon, QImage, QKeySequence, QPainter, QPainterPath,
    QPainterPathStroker, QPen, QPixmap, QSyntaxHighlighter, QTextCharFormat,
)
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QFileDialog, QFormLayout,
    QFrame, QGraphicsPathItem, QGraphicsPixmapItem, QGraphicsRectItem, QGraphicsScene,
    QGraphicsView, QHBoxLayout, QLabel, QLineEdit, QListWidget, QMainWindow, QMenu,
    QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QListWidgetItem, QShortcut, QSpinBox,
    QSplitter, QStatusBar, QTabWidget, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
    QWidget,
)

CN = {
    "backtracker": "热点轨迹", "barb": "风羽", "basemap": "底图边框", "batch": "批处理",
    "begin": "开图", "blockmean": "块平均", "blockmedian": "块中值", "blockmode": "块众数",
    "clear": "清除设置", "clip": "多边形裁剪", "coast": "海岸线", "colorbar": "色标条",
    "contour": "散点等值线", "coupe": "震源剖面", "dimfilter": "方向滤波", "docs": "模块文档",
    "earthtide": "固体潮", "end": "收图", "events": "事件符号", "figure": "图件属性",
    "filter1d": "一维滤波", "fitcircle": "拟合圆", "fzanalyzer": "分形分析", "fzblender": "分形混合",
    "gmt2kml": "表转 KML", "gmtbinstats": "分箱统计", "gmtconnect": "线段连接", "gmtconvert": "表格变换",
    "gmtdefaults": "默认参数", "gmtflexure": "挠曲计算", "gmtget": "读取参数", "gmtgravmag3d": "三维重力",
    "gmtinfo": "表格信息", "gmtisf": "地震格式", "gmtlogo": "标志", "gmtmath": "表格运算",
    "gmtpmodeler": "板块模型", "gmtregress": "回归", "gmtselect": "空间筛选", "gmtset": "设置参数",
    "gmtsimplify": "简化折线", "gmtspatial": "空间量算", "gmtsplit": "拆分表", "gmtvector": "矢量运算",
    "gmtwhich": "查找文件", "gpsgridder": "GPS 网格化", "gravfft": "重力谱", "gravprisms": "棱柱重力",
    "grd2cpt": "网格制色标", "grd2kml": "网格转 KML", "grd2xyz": "网格转表格", "grdbarb": "网格风羽",
    "grdblend": "网格融合", "grdclip": "网格截断", "grdcontour": "网格等值线", "grdconvert": "网格格式",
    "grdcut": "网格裁剪", "grdedit": "网格编辑", "grdfft": "网格谱", "grdfill": "网格填补",
    "grdfilter": "网格滤波", "grdflexure": "网格挠曲", "grdgdal": "GDAL 网格", "grdgradient": "方向梯度",
    "grdgravmag3d": "网格重力", "grdhisteq": "直方图均衡", "grdimage": "网格成像", "grdinfo": "网格信息",
    "grdinterpolate": "网格插值", "grdlandmask": "陆地掩膜", "grdmask": "多边形掩膜", "grdmath": "网格运算",
    "grdmix": "网格混合", "grdpaste": "网格粘贴", "grdpmodeler": "板块网格", "grdproject": "网格投影",
    "grdredpol": "化极", "grdrotater": "网格旋转", "grdsample": "重采样", "grdseamount": "海山模型",
    "grdselect": "网格筛选", "grdshake": "震动图", "grdspotter": "热点网格", "grdtrack": "沿迹采样",
    "grdtrend": "趋势面", "grdvector": "网格矢量", "grdview": "三维表面", "grdvolume": "网格体积",
    "grdvs30": "场地速度", "greenspline": "格林样条", "gshhg": "岸线数据", "histogram": "直方图",
    "hotspotter": "热点", "image": "贴图", "img2grd": "图像转网格", "inset": "内插图",
    "kml2gmt": "KML 转表", "legend": "图例", "makecpt": "制作色标", "mapproject": "地图投影",
    "mask": "无数据掩膜", "meca": "震源机制", "mgd77convert": "MGD77 转换", "mgd77header": "MGD77 头段",
    "mgd77info": "MGD77 信息", "mgd77list": "MGD77 列表", "mgd77magref": "地磁参考", "mgd77manage": "MGD77 管理",
    "mgd77path": "MGD77 路径", "mgd77sniffer": "MGD77 检查", "mgd77track": "MGD77 航迹", "mlconverter": "磁性时转换",
    "movie": "动画", "nearneighbor": "近邻网格化", "nswing": "走时", "originater": "起源点",
    "plot": "点线面", "plot3d": "三维点线", "polar": "极区图", "polespotter": "极点",
    "project": "测线投影", "psconvert": "PS 转换", "rose": "玫瑰图", "rotconverter": "旋转转换",
    "rotsmoother": "旋转平滑", "sac": "SAC 波形", "sample1d": "一维采样", "segy": "SEG-Y 地震剖面",
    "segy2grd": "SEG-Y 转网格", "segyz": "SEG-Y 三维剖面", "solar": "日照", "spectrum1d": "一维谱",
    "sph2grd": "球谐转网格", "sphdistance": "球面距离", "sphinterpolate": "球面插值", "sphtriangulate": "球面三角",
    "subplot": "分幅", "surface": "曲面网格化", "talwani2d": "二维位场", "talwani3d": "三维位场",
    "ternary": "三元图", "text": "文字注记", "trend1d": "一维趋势", "trend2d": "二维趋势",
    "triangulate": "三角网格化", "velo": "速度矢量", "wiggle": "波形曲线", "x2sys_binlist": "交叉点分箱",
    "x2sys_cross": "交叉点", "x2sys_datalist": "航迹数据", "x2sys_get": "读取航迹", "x2sys_init": "初始化航迹库",
    "x2sys_list": "航迹列表", "x2sys_merge": "合并航迹", "x2sys_put": "写入航迹", "x2sys_report": "交叉点报告",
    "x2sys_solve": "交叉点平差", "xyz2grd": "表格转网格",
}
KEYS = {
    "grdcut": "裁剪 切割 子集", "grdtrack": "沿迹采样 采样 轨迹", "mlconverter": "磁性时 磁异常 时间 转换",
    "grdimage": "成像 地形 填色", "coast": "海岸 岸线", "colorbar": "色标 色带 图例",
    "makecpt": "色标 色带 颜色", "grdgradient": "梯度 阴影 山影 方位", "grdcontour": "等值线 等高线",
    "surface": "网格化 曲面", "text": "注记 文字 标注", "plot": "散点 符号", "grdsample": "重采样",
}
TASKS = [
    ("grid", "网格处理", {"grid_proc", "grid_io"}),
    ("map", "地图绘制", {"plotting"}),
    ("table", "表格处理", {"table_grid", "table_proc"}),
    ("pot", "位场分析", {"potential"}),
    ("seis", "地震与航迹", {"seismic", "spotter", "mgd77", "x2sys"}),
    ("misc", "会话与其他", {"session", "defaults", "other_supp"}),
]
FAV0 = ["grdcut", "grdgradient", "grdsample", "grdimage", "coast", "grdcontour", "colorbar", "makecpt", "text", "plot", "surface", "blockmedian"]
PROJS = [(code, f"{spec['name']} ({code})") for code, spec in gmt_modules_ext.PROJECTIONS.items()]
PROJ_NAME = dict(PROJS)
PORT_COLOR = {"grid": "#2f9e57", "cpt": "#12a06a", "intensity": "#7b61c9", "layer": "#7b61c9", "table": "#d48806", "file": "#8b95a1", "text": "#8b95a1"}
SUBCMD = {"figure": "图件名 png,pdf", "subplot": "begin 2x1 -Fs12c/8c", "inset": "begin -DjTR+w3c", "x2sys_init": "TRACK", "batch": "", "movie": ""}
SKIP_UI = {"make_png", "png_name"}


def _uid(prefix: str) -> str:
    return prefix + uuid.uuid4().hex[:6]


def _safe_name(text: str) -> str:
    bad = '<>:"/\\|?*'
    out = "".join("_" if c in bad or ord(c) < 32 else c for c in (text or "")).strip(" .")
    return out or "未命名"


def _blank_flow(title: str = "未命名", snap: dict | None = None) -> dict:
    """一个工作流页自己的快照、撤销重做、文件名、修改状态和运行状态。"""
    return {
        "uid": _uid("f"), "title": title, "snap": snap, "undo": [], "redo": [],
        "path": "", "dirty": False, "status": {}, "st_run": "",
    }


def _root() -> Path:
    return server.ROOT


def _icon_file() -> Path | None:
    for p in (
        server.STATIC / "icon.png", _root() / "static" / "icon.png",
        server.STATIC / "icon.ico", _root() / "static" / "icon.ico",
        server.STATIC / "icon.jpg", _root() / "static" / "icon.jpg",
    ):
        if p.is_file():
            return p
    return None


def _logo_pixmap(size: int, widget: QWidget | None = None, rim: bool = False) -> QPixmap:
    path = _icon_file()
    if not path:
        return QPixmap()
    dpr = max(1.0, widget.devicePixelRatioF() if widget is not None else 1.0)
    edge = max(1, int(round(size * dpr)))
    img = QImage(str(path)).convertToFormat(QImage.Format_ARGB32_Premultiplied)
    # 一次从 1024 缩到十几像素会糊，逐级减半再缩到目标尺寸。
    while img.width() >= edge * 2:
        img = img.scaled(img.width() // 2, img.height() // 2, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    img = img.scaled(edge, edge, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    if rim:
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        w = max(1.0, dpr)
        p.setPen(QPen(QColor(255, 255, 255, 90), w))
        p.setBrush(Qt.NoBrush)
        r = edge * 0.23
        p.drawRoundedRect(QRectF(w / 2, w / 2, edge - w, edge - w), r, r)
        p.end()
    pix = QPixmap.fromImage(img)
    pix.setDevicePixelRatio(dpr)
    return pix


TYPE_ZH = {
    "grid": "网格", "cpt": "色标", "intensity": "阴影强度", "layer": "图层",
    "table": "表格", "file": "文件", "text": "文本",
}


SHORTCUTS_TEXT = """快捷键
  F1              看鼠标所指控件的说明（没有指向控件时看当前节点的模块说明）
  右键             任一参数标签、输入框、下拉框、端口或模块库条目：直接打开该项说明
  Ctrl+Enter      运行全部
  Ctrl+S          保存当前工作流页；Ctrl+Shift+S 另存为
  Ctrl+Z / Ctrl+Y 撤销 / 重做（每个工作流页各自独立）
  Ctrl+C / Ctrl+V 复制 / 粘贴所选节点
  Delete          删除所选节点或连线
  Esc             取消正在拖的连线

故障排查
  1. 提示「没有找到 gmt.exe」：程序旁的 gmt 文件夹被移走或改名了。请解压完整的发布包，文件夹名保持英文。
  2. 节点变红、日志里有「Cannot find file」：输入文件路径写错，或文件被删除。右键输入框看要求，重新浏览选择。
  3. 「投影不完整」：兰勃特、阿尔伯斯等圆锥投影要填中央经线、原点纬度和两条标准纬线，缺一项都不能出图。
  4. 「Option -X: ...」：该参数格式与 GMT 语法不符。右键该项看「怎么填」和「示例」。
  5. 图里范围不对：先看「地图范围」卡片的四个边界，它们与高级页的 -R 同步，以卡片为准。
  6. 中文路径或空格：软件会自动中转到 C:\\Users\\Public\\gmt_stage 运行，不需要手动改名。
  7. 运行很慢或想中止：工具栏「停止」。中止后图窗不会显示旧结果。
  8. 程序意外关闭：重新打开后所有工作流页会自动恢复；已保存的工程文件不受影响。
  9. mlconverter 使用 GMT 6.7.0 的四套磁性时年代表做兼容换算。未知年龄显示为 NaN。
"""


def help_text(module: str, flag: str | None, key: str | None = None) -> str:
    packet = gmt_semantics.help_packet(module, flag, key)
    usage = packet["usage"].replace("⏎ ", "").replace("⏎", "")
    lines = [
        f"模块  {packet.get('cn') or module}  {module}（{packet.get('category') or ''}）",
        f"功能  {packet['function']}",
        f"标准调用  {usage if len(usage) <= 220 else usage[:220] + ' …'}",
        "输入  " + "；".join(packet["inputs"]),
        "输出  " + "；".join(packet["outputs"]),
    ]
    entry = packet.get("field") or packet.get("option")
    if entry:
        title = entry.get("title") or entry.get("label", "")
        lines = [f"{packet['cn']}   ·   {module}  {('-' + flag) if flag else ''}    {title}", ""]
        sections = dict(gmt_semantics.HELP_SECTIONS)
        for k in ("zh", "fill", "example", "unset", "unit", "range", "depends", "errors", "orig"):
            text = (entry.get(k) or "").strip()
            if k == "orig" and entry.get("syntax"):
                lines += ["", "GMT 语法    " + entry["syntax"]]
            if text:
                lines += [f"【{sections[k]}】", text, ""]
        lines.pop()
    else:
        lines += ["", "在任一参数的标签或输入框上右键（或按 F1），看这一项自己的说明。",
                  f"示例  {packet.get('example') or ''}",
                  f"GMT 原文  {packet.get('title_en') or ''}"]
    return "\n".join(lines)


def _input_keys(port: dict) -> tuple[str, str]:
    """主网格、阴影网格、第二分量和表格各用各的字段，不能写进同一个路径。"""
    if port.get("id") == "comp2":
        return "src_comp2", "comp2_path"
    kind = port.get("type")
    if kind == "intensity":
        return "src_intensity", "intensity_path"
    if kind == "grid":
        return "src_grid", "infile_path"
    if kind == "table":
        return "src_table", "table_path"
    if kind == "cpt":
        return "src_cpt", "opt_C"
    pid = port.get("id") or ""
    if kind == "file":
        return "", "infile_path" if pid in ("file", "infile", "") else f"{pid}_path"
    return "", pid if pid and pid != "text" else "extra_pos"


def nearest_port(ports: list[dict], pos: tuple[float, float], radius: float) -> dict | None:
    """在半径内找最近的端口。半径用场景坐标，调用方按视图缩放换算。"""
    return _nearest_xy(ports, pos, radius, "x", "y")


def nearest_screen(ports: list[dict], pos: tuple[float, float], radius_px: float, prefer_type: str | None = None) -> dict | None:
    """按屏幕像素命中。半径不随画布缩放变化。有兼容类型时先在兼容端口里吸附。"""
    inside = []
    px, py = pos
    for port in ports:
        if "sx" not in port:
            continue
        d = ((port["sx"] - px) ** 2 + (port["sy"] - py) ** 2) ** 0.5
        if d <= radius_px:
            inside.append((d, port))
    if not inside:
        return None
    if prefer_type:
        good = [item for item in inside if item[1].get("type") == prefer_type]
        if good:
            inside = good
    inside.sort(key=lambda item: item[0])
    return inside[0][1]


def _nearest_xy(ports: list[dict], pos: tuple[float, float], radius: float, xkey: str, ykey: str) -> dict | None:
    best = None
    best_d = radius
    px, py = pos
    for port in ports:
        if port.get("side") not in ("in", "out"):
            continue
        d = ((port[xkey] - px) ** 2 + (port[ykey] - py) ** 2) ** 0.5
        if d <= best_d:
            best = port
            best_d = d
    return best


def _catalog() -> dict:
    return server.MODULE_CATALOG or {"modules": [], "groups": []}


def _mod(name: str) -> dict | None:
    return gmt_modules_ext.module_by_name(_catalog(), name)


def _cn(name: str) -> str:
    if name in CN:
        return CN[name]
    m = _mod(name)
    title = (m or {}).get("title") or ""
    return title.split(",")[0][:18] if title else name


def _ctx(cancel=None) -> dict:
    return {
        "GMT": server.GMT, "gmt_env": server.gmt_env, "ROOT": server.ROOT, "OUTPUT": server.OUTPUT,
        "UPLOADS": server.UPLOADS, "WORK": server.WORK, "Log": server.Log, "run_gmt": server.run_gmt,
        "catalog": server.MODULE_CATALOG, "PIPELINE": server.PIPELINE, "cancel": cancel,
    }


def _prefs_path() -> Path:
    return _root() / "ui_prefs.json"


def _load_prefs() -> dict:
    try:
        data = json.loads(_prefs_path().read_text(encoding="utf-8"))
    except Exception:
        data = {}
    data.setdefault("favorites", list(FAV0))
    data.setdefault("recent", [])
    return data


def _save_prefs(data: dict) -> None:
    if "--selftest" in sys.argv:
        return
    try:
        _prefs_path().write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def _sample_grid() -> str:
    return str(_root() / "sample" / "sample_grid_wpac.grd")


def _wide_grid() -> tuple[str, tuple[str, str, str, str]]:
    wide = _root() / "sample" / "wpac_120_160_10m.grd"
    if wide.is_file():
        return str(wide), ("120", "160", "5", "33")
    return _sample_grid(), ("140", "170", "10", "30")


def _num_text(v) -> str:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    if abs(f - round(f)) < 1e-6:
        return str(int(round(f)))
    return f"{f:g}"


def _hem_lon(v: str) -> str:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return v
    return f"{abs(f):g}°{'E' if f >= 0 else 'W'}"


def _hem_lat(v: str) -> str:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return v
    return f"{abs(f):g}°{'N' if f >= 0 else 'S'}"


def frameless_hit(window, eventType, message):
    try:
        et = bytes(eventType)
    except Exception:
        return None
    if et != b"windows_generic_MSG":
        return None
    try:
        import ctypes
        from ctypes import wintypes
        msg = wintypes.MSG.from_address(int(message))
    except Exception:
        return None
    if msg.message != 0x0084 or window.isMaximized():
        return None
    x = ctypes.c_short(msg.lParam & 0xFFFF).value
    y = ctypes.c_short((msg.lParam >> 16) & 0xFFFF).value
    pos = window.mapFromGlobal(QPoint(x, y))
    m, w, h = 6, window.width(), window.height()
    left, right = pos.x() < m, pos.x() > w - m
    top, bottom = pos.y() < m, pos.y() > h - m
    if top and left:
        return True, 13
    if top and right:
        return True, 14
    if bottom and left:
        return True, 16
    if bottom and right:
        return True, 17
    if left:
        return True, 10
    if right:
        return True, 11
    if top:
        return True, 12
    if bottom:
        return True, 15
    return None


class TitleBar(QWidget):
    def __init__(self, window, subtitle: str = ""):
        super().__init__(window)
        self.setObjectName("titleBar")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedHeight(36)
        self._drag = None
        self._origin = None
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 0, 0)
        lay.setSpacing(2)
        self.logo = QLabel()
        self.logo.setPixmap(_logo_pixmap(22, self, rim=True))
        self.logo.setContentsMargins(0, 0, 4, 0)
        self.title = QLabel("GMT 绘图")
        self.title.setObjectName("appTitle")
        lay.addWidget(self.logo)
        lay.addWidget(self.title)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("appTitle")
            sub.setStyleSheet("color:#c5cad3; padding-left:8px;")
            lay.addWidget(sub)
        self.menus = QHBoxLayout()
        self.menus.setSpacing(0)
        lay.addLayout(self.menus)
        lay.addStretch(1)
        for text, name, slot in (("—", "winBtn", window.showMinimized), ("□", "winBtn", window._toggle_max), ("×", "winClose", window.close)):
            b = QPushButton(text)
            b.setObjectName(name)
            b.setFixedSize(42, 36)
            b.clicked.connect(slot)
            lay.addWidget(b)

    def add_menu(self, text: str, menu: QMenu) -> QPushButton:
        b = QPushButton(text)
        b.setObjectName("menuBtn")
        b.setMenu(menu)
        b.setFlat(True)
        self.menus.addWidget(b)
        return b

    def mousePressEvent(self, event):
        child = self.childAt(event.pos())
        if event.button() == Qt.LeftButton and not isinstance(child, (QPushButton, QToolButton)):
            self._drag = event.globalPos()
            self._origin = self.window().frameGeometry().topLeft()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag is not None and not self.window().isMaximized():
            self.window().move(self._origin + event.globalPos() - self._drag)
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        child = self.childAt(event.pos())
        if not isinstance(child, (QPushButton, QToolButton)):
            self.window()._toggle_max()


class FlowNode:
    def __init__(self, module: str, x: float, y: float, fields: dict | None = None, nid: str | None = None, seq: int = 0):
        self.id = nid or _uid("n")
        self.module = module
        self.x = float(x)
        self.y = float(y)
        self.fields = dict(fields or {})
        # Only populate simple fields if the original option round-trips exactly.
        f = self.fields
        if gmt_semantics.binds_region(module) and f.get("opt_R_on")!="0" and not any(f.get(k) for k in gmt_modules_ext.REGION_KEYS):
            f.update(gmt_modules_ext.parse_region(str(f.get("opt_R") or "")) or {})
        if gmt_semantics.binds_projection(module) and f.get("opt_J_on")!="0" and not f.get("proj_code"):
            raw = str(f.get("opt_J") or "")
            parsed = gmt_modules_ext.parse_projection(raw)
            if parsed and gmt_modules_ext.projection_arg(parsed)==(raw,[]):
                f.update(parsed)
        self.seq = seq
        self.status = ""
        self.missing = _mod(module) is None


class FlowEdge:
    def __init__(self, src: str, dst: str, src_port: str, dst_port: str, kind: str, eid: str | None = None):
        self.id = eid or _uid("e")
        self.src = src
        self.dst = dst
        self.src_port = src_port
        self.dst_port = dst_port
        self.kind = kind


class JobThread(QThread):
    done = pyqtSignal(object)

    def __init__(self, kind: str, payload: dict, cancel):
        super().__init__()
        self.kind = kind
        self.payload = payload
        self.cancel = cancel

    def run(self):
        try:
            if self.kind == "plot":
                res = server.build_plot(self.payload, {})
                res.setdefault("ok", True)
                res["engine"] = "classic"
            elif self.kind == "rerender":
                res = self.payload["call"]()
            else:
                res = gmt_modules_ext.run_workflow(_ctx(self.cancel), self.payload)
                res["engine"] = "workflow"
        except Exception as exc:
            res = {"ok": False, "error": str(exc), "log": traceback.format_exc()}
        res["_kind"] = self.kind
        self.done.emit(res)


def _summary(node: FlowNode) -> str:
    f = node.fields
    if node.module in ("grdcut", "grdimage", "grdview", "grdcontour") and all(f.get(k) for k in ("region_w", "region_e", "region_s", "region_n")):
        if node.module == "grdcut":
            return f"范围  { _num_text(f['region_w'])}/{_num_text(f['region_e'])}/{_num_text(f['region_s'])}/{_num_text(f['region_n'])}"
    if f.get("opt_R") and node.module == "grdcut":
        return "范围  " + f["opt_R"]
    if node.module == "grdgradient" and f.get("azimuth"):
        return f"方位角  {f['azimuth']}°"
    if node.module == "coast" and f.get("pen_w"):
        return f"线宽  {f['pen_w']} pt"
    if node.module == "colorbar":
        return {"bottom": "位置  底部 · 水平", "right": "位置  右侧 · 垂直"}.get(f.get("bar_pos") or "", "")
    if node.module == "makecpt" and f.get("cpt_name"):
        return f"色带  {f['cpt_name']}"
    return ""


def _port_color(ptype: str, side: str, plotting: bool) -> str:
    if ptype == "grid" and side == "in" and plotting:
        return "#2f6fed"
    return PORT_COLOR.get(ptype, "#8b95a1")


class NodeItem(QGraphicsRectItem):
    def __init__(self, node: FlowNode):
        self.node = node
        self.picked = False
        self.hot = ""
        self.hints: dict[str, str] = {}
        self.geom: list[dict] = []
        ports = gmt_modules_ext.module_ports(_mod(node.module))
        self.ins = ports["in"]
        self.outs = ports["out"]
        self.summary = _summary(node)
        n = max(len(self.ins), len(self.outs), 1)
        self.W = 206
        self.H = 12 + 28 + (18 if self.summary else 0) + n * 22 + 8
        super().__init__(0, 0, self.W, self.H)
        self.setPos(node.x, node.y)
        self.setZValue(2)
        self.setFlag(QGraphicsRectItem.ItemSendsGeometryChanges, True)
        self._layout_ports()

    def _layout_ports(self):
        self.geom = []
        top = 12 + 28 + (18 if self.summary else 0)
        for i, p in enumerate(self.ins):
            self.geom.append({**p, "side": "in", "pt": QPointF(0, top + 11 + i * 22)})
        for i, p in enumerate(self.outs):
            self.geom.append({**p, "side": "out", "pt": QPointF(self.W, top + 11 + i * 22)})

    def refresh(self):
        self.summary = _summary(self.node)
        self.update()

    def boundingRect(self):
        return QRectF(-14, -8, self.W + 28, self.H + 16)

    def port_scene(self, pid: str, side: str) -> QPointF:
        for g in self.geom:
            if g["id"] == pid and g["side"] == side:
                return self.mapToScene(g["pt"])
        return self.mapToScene(QPointF(0 if side == "in" else self.W, self.H / 2))

    def hit(self, scene_pos: QPointF, scale: float = 1.0):
        p = self.mapFromScene(scene_pos)
        radius = 18.0 / max(0.35, scale)
        best = None
        best_d = radius
        for g in self.geom:
            d = ((p.x() - g["pt"].x()) ** 2 + (p.y() - g["pt"].y()) ** 2) ** 0.5
            if d <= best_d:
                best, best_d = g, d
        if best:
            return best
        if QRectF(0, 0, self.W, self.H).contains(p):
            return {"id": "body", "side": "body"}
        return None

    def paint(self, painter: QPainter, option, widget=None):
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(20, 24, 28, 18))
        painter.drawRoundedRect(QRectF(1, 2, self.W, self.H), 8, 8)
        painter.setBrush(QColor("#fff7f4") if self.node.status == "error" else QColor("#ffffff"))
        if self.node.status == "error":
            pen, width = QColor("#c4473a"), 1.6
        elif self.picked:
            pen, width = QColor("#2f6fed"), 1.8
        elif self.node.status == "ok":
            pen, width = QColor("#d5dbe3"), 1.0
        else:
            pen, width = QColor("#d5dbe3"), 1.0
        painter.setPen(QPen(pen, width))
        painter.drawRoundedRect(QRectF(0.5, 0.5, self.W - 1, self.H - 1), 8, 8)
        painter.setPen(QColor("#1f2328"))
        font = painter.font()
        font.setPixelSize(13)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(QRectF(28, 8, self.W - 64, 20), Qt.AlignVCenter | Qt.AlignLeft, _cn(self.node.module))
        font.setBold(False)
        font.setPixelSize(12)
        painter.setFont(font)
        painter.setPen(QColor("#8b95a1"))
        painter.drawText(QRectF(28, 8, self.W - 48, 20), Qt.AlignVCenter | Qt.AlignRight, self.node.module)
        glyph = gmt_icons.icon(gmt_icons.module_kind(self.node.module), 16, "#1f4e89" if self.picked else "#2457b2")
        painter.drawPixmap(QRectF(8, 9, 16, 16), glyph.pixmap(16, 16), QRectF(0, 0, 16, 16))
        if self.node.status == "ok":
            painter.setBrush(QColor("#1f9d55"))
            painter.drawEllipse(QRectF(self.W - 22, 10, 12, 12))
            painter.setPen(QPen(QColor("white"), 1.4))
            painter.drawLine(int(self.W - 19), 16, int(self.W - 16), 19)
            painter.drawLine(int(self.W - 16), 19, int(self.W - 12), 13)
        elif self.node.status == "error":
            painter.setBrush(QColor("#c4473a"))
            painter.drawEllipse(QRectF(self.W - 22, 10, 12, 12))
        elif self.node.status == "running":
            painter.setBrush(QColor("#2f6fed"))
            painter.drawEllipse(QRectF(self.W - 22, 10, 12, 12))
        y = 36
        if self.summary:
            painter.setPen(QColor("#5c6570"))
            painter.drawText(QRectF(12, y, self.W - 24, 16), Qt.AlignVCenter, self.summary)
        plotting = bool(_mod(self.node.module) and _mod(self.node.module).get("is_plotting"))
        painter.setFont(font)
        for g in self.geom:
            col = QColor(_port_color(g["type"], g["side"], plotting or self.node.module in ("grdimage", "grdview", "grdcontour")))
            mark = self.hints.get(g["id"] + ":" + g["side"])
            if mark == "no":
                col.setAlpha(70)
            radius = 8 if g["id"] == self.hot else 6
            if mark == "yes":
                painter.setPen(QPen(col, 2))
                painter.setBrush(Qt.NoBrush)
                painter.drawEllipse(g["pt"], radius + 3, radius + 3)
            painter.setPen(QPen(QColor("white"), 1.2))
            painter.setBrush(col)
            painter.drawEllipse(g["pt"], radius, radius)
            painter.setPen(QColor("#5c6570"))
            if g["side"] == "in":
                painter.drawText(QRectF(12, g["pt"].y() - 9, 80, 18), Qt.AlignVCenter, g["label"])
            else:
                painter.drawText(QRectF(self.W - 92, g["pt"].y() - 9, 78, 18), Qt.AlignRight | Qt.AlignVCenter, g["label"])


class EdgeItem(QGraphicsPathItem):
    def __init__(self, edge: FlowEdge):
        super().__init__()
        self.edge = edge
        self.picked = False
        self.setZValue(1)

    def retie(self, a: QPointF, b: QPointF):
        path = QPainterPath(a)
        dx = max(48.0, abs(b.x() - a.x()) * 0.45)
        path.cubicTo(a.x() + dx, a.y(), b.x() - dx, b.y(), b.x(), b.y())
        self.setPath(path)

    def shape(self):
        stroker = QPainterPathStroker()
        stroker.setWidth(10)
        return stroker.createStroke(self.path())

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.Antialiasing)
        col = QColor("#1d4ed8") if self.picked else QColor("#3b82f6")
        painter.setPen(QPen(col, 2.2 if self.picked else 1.7, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(self.path())


class Canvas(QGraphicsView):
    def __init__(self, host: "MainWindow"):
        super().__init__()
        self.host = host
        self.setScene(QGraphicsScene(self))
        self.setSceneRect(-1600, -1200, 4800, 3600)
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setAcceptDrops(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._wire = None
        self._temp = None
        self._rubber = None
        self._pan = None
        self.hud = QWidget(self.viewport())
        self.hud.setObjectName("hud")
        row = QHBoxLayout(self.hud)
        row.setContentsMargins(4, 2, 4, 2)
        row.setSpacing(2)
        for text, slot in (("－", lambda: host.zoom_by(1 / 1.12)), ("100%", host.zoom_reset), ("＋", lambda: host.zoom_by(1.12)), ("适应", host.fit)):
            b = QPushButton(text)
            b.setObjectName("tool")
            b.setFixedHeight(26)
            b.clicked.connect(slot)
            row.addWidget(b)
        self.hud.adjustSize()
        self.mini = MiniMap(self)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.hud.move(12, self.viewport().height() - self.hud.height() - 12)
        self.mini.move(self.viewport().width() - self.mini.width() - 12, self.viewport().height() - self.mini.height() - 12)
        self.mini.update()

    def drawBackground(self, painter, rect):
        painter.fillRect(rect, QColor("#f3f5f8"))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(190, 196, 204))
        step = 18
        x0 = int(rect.left()) - int(rect.left()) % step
        y0 = int(rect.top()) - int(rect.top()) % step
        x = x0
        while x < rect.right():
            y = y0
            while y < rect.bottom():
                painter.drawEllipse(QPointF(x, y), 1.05, 1.05)
                y += step
            x += step

    def wheelEvent(self, event):
        self.host.zoom_by(1.12 if event.angleDelta().y() > 0 else 1 / 1.12)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat("application/x-gmt-module"):
            event.acceptProposedAction()
        else:
            event.ignore()

    def dragMoveEvent(self, event):
        self.dragEnterEvent(event)

    def dropEvent(self, event):
        name = bytes(event.mimeData().data("application/x-gmt-module")).decode("utf-8")
        pos = self.mapToScene(event.pos())
        self.host.add_node_user(name, pos.x() - 90, pos.y() - 30)
        event.acceptProposedAction()

    def _view_scale(self) -> float:
        return max(0.35, abs(self.transform().m11()))

    def _ports(self) -> list[dict]:
        found = []
        for item in self.host.node_items.values():
            for g in item.geom:
                pt = item.mapToScene(g["pt"])
                sp = self.mapFromScene(pt)
                found.append({
                    "node": item.node.id, "id": g["id"], "type": g["type"], "side": g["side"],
                    "label": g["label"], "x": pt.x(), "y": pt.y(),
                    "sx": float(sp.x()), "sy": float(sp.y()), "item": item,
                })
        return found

    def _port_at_screen(self, view_pos, side: str | None = None) -> dict | None:
        ports = self._ports()
        if side:
            ports = [p for p in ports if p["side"] == side]
        return nearest_screen(ports, (float(view_pos.x()), float(view_pos.y())), 14)

    def _begin_wire(self, src: str, port: str, ptype: str, hold_edge: str = ""):
        self._wire = {"src": src, "port": port, "type": ptype, "hold_edge": hold_edge}
        self.setFocus()
        self._temp = QGraphicsPathItem()
        self._temp.setZValue(3)
        self.scene().addItem(self._temp)
        self._mark_compatible(ptype)

    def _mark_compatible(self, ptype: str):
        for item in self.host.node_items.values():
            item.hints = {}
            item.hot = ""
            for g in item.geom:
                if g["side"] != "in":
                    continue
                item.hints[g["id"] + ":in"] = "yes" if g["type"] == ptype else "no"
            item.update()

    def _clear_marks(self):
        for item in self.host.node_items.values():
            if item.hints or item.hot:
                item.hints = {}
                item.hot = ""
                item.update()

    def _cancel_wire(self):
        if self._temp:
            self.scene().removeItem(self._temp)
        self._wire = None
        self._temp = None
        self._clear_marks()
        self.host.st_run.setText("已取消改接，原来的连线还在")

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and self._wire:
            self._cancel_wire()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        pos = self.mapToScene(event.pos())
        if event.button() == Qt.MiddleButton or (event.button() == Qt.LeftButton and event.modifiers() & Qt.AltModifier):
            self._pan = event.pos()
            self.setCursor(Qt.ClosedHandCursor)
            return
        if event.button() == Qt.LeftButton:
            hit = self._port_at_screen(event.pos())
            if hit and hit.get("side") == "out":
                self._begin_wire(hit["node"], hit["id"], hit["type"])
                return
            if hit and hit.get("side") == "in":
                linked = next((e for e in self.host.edges if e.dst == hit["node"] and e.dst_port == hit["id"]), None)
                if linked:
                    self._begin_wire(linked.src, linked.src_port, hit["type"], linked.id)
                    return
        item = self._top(pos)
        if event.button() == Qt.LeftButton and isinstance(item, NodeItem):
            self.host.select_node(item.node.id, bool(event.modifiers() & Qt.ControlModifier))
            self._moving = True
            self._press = pos
            self._origins = {n.id: (n.x, n.y) for n in self.host.nodes if n.id in self.host.sel_nodes}
            return
        if event.button() == Qt.LeftButton and isinstance(item, EdgeItem):
            ends = self._ports()
            near = nearest_screen(
                [p for p in ends if p["node"] in (item.edge.src, item.edge.dst)],
                (float(event.pos().x()), float(event.pos().y())),
                14,
            )
            if near and ((near["node"] == item.edge.src and near["side"] == "out") or (near["node"] == item.edge.dst and near["side"] == "in")):
                src_item = self.host.node_items.get(item.edge.src)
                ptype = "file"
                if src_item:
                    src_port = next((g for g in src_item.geom if g["id"] == item.edge.src_port and g["side"] == "out"), None)
                    if src_port:
                        ptype = src_port["type"]
                self._begin_wire(item.edge.src, item.edge.src_port, ptype, item.edge.id)
                return
            self.host.select_edge(item.edge.id)
            return
        if event.button() == Qt.LeftButton:
            self.host.clear_selection()
            self._rubber = (pos, pos)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        pos = self.mapToScene(event.pos())
        if self._pan is not None:
            delta = event.pos() - self._pan
            self._pan = event.pos()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            return
        if self._wire and self._temp is not None:
            src = self.host.node_items.get(self._wire["src"])
            if src:
                snap = nearest_screen(
                    [p for p in self._ports() if p["side"] == "in" and p["node"] != self._wire["src"]],
                    (float(event.pos().x()), float(event.pos().y())),
                    18,
                    self._wire["type"],
                )
                end = pos
                color = "#94a3b8"
                for item in self.host.node_items.values():
                    item.hot = ""
                if snap:
                    end = QPointF(snap["x"], snap["y"])
                    same = snap["type"] == self._wire["type"]
                    color = "#2563eb" if same else "#c4473a"
                    snap["item"].hot = snap["id"]
                    snap["item"].update()
                    self.host.st_run.setText(
                        f"接到 {snap['label']}（{TYPE_ZH.get(snap['type'], snap['type'])}）"
                        if same else
                        f"不能接：{TYPE_ZH.get(self._wire['type'], self._wire['type'])} 和 {TYPE_ZH.get(snap['type'], snap['type'])} 不是同一种数据"
                    )
                a = src.port_scene(self._wire["port"], "out")
                path = QPainterPath(a)
                path.cubicTo(a.x() + 60, a.y(), end.x() - 60, end.y(), end.x(), end.y())
                self._temp.setPath(path)
                self._temp.setPen(QPen(QColor(color), 1.8, Qt.SolidLine, Qt.RoundCap))
            return
        if getattr(self, "_moving", False) and event.buttons() & Qt.LeftButton:
            delta = pos - self._press
            for nid, (x, y) in self._origins.items():
                item = self.host.node_items.get(nid)
                if item:
                    item.setPos(x + delta.x(), y + delta.y())
                    item.node.x, item.node.y = x + delta.x(), y + delta.y()
            self.host.redraw_edges()
            self.mini.update()
            return
        if self._rubber is not None:
            self._rubber = (self._rubber[0], pos)
            self.viewport().update()
            return
        item = self._top(pos)
        if isinstance(item, NodeItem):
            hit = item.hit(pos, self._view_scale())
            if hit and hit.get("side") in ("in", "out"):
                self.setToolTip(f"{hit['label']} · {TYPE_ZH.get(hit['type'], hit['type'])}")
                self.setCursor(Qt.CrossCursor)
            else:
                self.setToolTip("")
                self.setCursor(Qt.ArrowCursor)
        else:
            self.setCursor(Qt.ArrowCursor)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._pan is not None:
            self._pan = None
            self.setCursor(Qt.ArrowCursor)
            return
        if getattr(self, "_moving", False):
            self._moving = False
            if any(abs(self.host._node(i).x - xy[0]) > 1 or abs(self.host._node(i).y - xy[1]) > 1 for i, xy in getattr(self, "_origins", {}).items() if self.host._node(i)):
                self.host.touch()
            return
        if self._wire:
            pos = self.mapToScene(event.pos())
            snap = nearest_screen(
                [p for p in self._ports() if p["side"] == "in" and p["node"] != self._wire["src"]],
                (float(event.pos().x()), float(event.pos().y())),
                18,
                self._wire["type"],
            )
            self.host.finish_wire(self._wire, pos, snap)
            if self._temp:
                self.scene().removeItem(self._temp)
            self._wire = None
            self._temp = None
            self._clear_marks()
            return
        if self._rubber is not None:
            a, b = self._rubber
            rect = QRectF(a, b).normalized()
            self._rubber = None
            if rect.width() > 4 and rect.height() > 4:
                ids = [n.id for n in self.host.nodes if rect.contains(QPointF(n.x + 20, n.y + 20))]
                self.host.select_many(ids)
            self.viewport().update()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self._rubber:
            return
        a = self.mapFromScene(self._rubber[0])
        b = self.mapFromScene(self._rubber[1])
        painter = QPainter(self.viewport())
        painter.setPen(QPen(QColor("#2f6fed"), 1))
        painter.setBrush(QColor(47, 111, 237, 30))
        painter.drawRect(QRectF(a, b).normalized())

    def _top(self, pos: QPointF):
        for item in self.scene().items(pos):
            if isinstance(item, (NodeItem, EdgeItem)):
                return item
        return None

    def contextMenuEvent(self, event):
        pos = self.mapToScene(event.pos())
        item = self._top(pos)
        menu = QMenu(self)
        if isinstance(item, NodeItem):
            menu.addAction("模块说明", lambda n=item.node: self.host.show_help(n.module, None))
            hit = item.hit(pos, self._view_scale())
            if hit and hit.get("side") in ("in", "out"):
                menu.addAction(
                    f"端口说明：{hit['label']}",
                    lambda n=item.node, h=hit: self.host.show_port_help(n.module, h),
                )
            menu.addSeparator()
        menu.addAction("删除", self.host.delete_selection)
        menu.addAction("复制", self.host.copy_sel)
        menu.addAction("粘贴", self.host.paste_sel)
        menu.addSeparator()
        menu.addAction("西太平洋地形", lambda: self.host.load_terrain(True))
        menu.addAction("裁剪后成像", lambda: self.host.load_cut(True))
        menu.addAction("串联成图", self.host.chain)
        menu.addAction("自动布局", self.host.auto_layout)
        menu.exec_(event.globalPos())


class MiniMap(QWidget):
    def __init__(self, canvas: Canvas):
        super().__init__(canvas.viewport())
        self.canvas = canvas
        self.setFixedSize(136, 88)
        self.setObjectName("minimap")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QColor("#ffffff"))
        painter.setPen(QPen(QColor("#e1e4e8")))
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 6, 6)
        nodes = self.canvas.host.nodes
        if not nodes:
            return
        xs = [n.x for n in nodes] + [n.x + 200 for n in nodes]
        ys = [n.y for n in nodes] + [n.y + 80 for n in nodes]
        minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)
        spanx = max(40, maxx - minx)
        spany = max(40, maxy - miny)
        for n in nodes:
            x = 8 + (n.x - minx) / spanx * 120
            y = 8 + (n.y - miny) / spany * 72
            painter.setBrush(QColor("#2f6fed") if n.id in self.canvas.host.sel_nodes else QColor("#d5dbe3"))
            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(QRectF(x, y, 16, 10), 2, 2)

    def mousePressEvent(self, event):
        nodes = self.canvas.host.nodes
        if not nodes:
            return
        xs = [n.x for n in nodes]
        ys = [n.y for n in nodes]
        minx, maxx, miny, maxy = min(xs), max(xs) + 200, min(ys), max(ys) + 80
        sx = minx + (event.x() - 8) / 120 * max(40, maxx - minx)
        sy = miny + (event.y() - 8) / 72 * max(40, maxy - miny)
        self.canvas.centerOn(sx, sy)


class ModTree(QTreeWidget):
    def mimeTypes(self):
        return ["application/x-gmt-module"]

    def mimeData(self, items):
        data = QMimeData()
        name = items[0].data(0, Qt.UserRole) if items else ""
        if name:
            data.setData("application/x-gmt-module", QByteArray(str(name).encode("utf-8")))
        return data


class FigureView(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.SmoothPixmapTransform, True)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setBackgroundBrush(QColor("#eef1f4"))
        self.fit_mode = True
        self._pix_item = None
        self._pan_button = False

    def set_image(self, path: str):
        self.scene().clear()
        self._pix_item = None
        pix = QPixmap(path)
        if pix.isNull():
            return
        self._pix_item = QGraphicsPixmapItem(pix)
        self.scene().addItem(self._pix_item)
        self.scene().setSceneRect(QRectF(pix.rect()))
        self.fit_mode = True
        QTimer.singleShot(0, self.fit_now)

    def fit_now(self):
        if self._pix_item:
            self.fitInView(self._pix_item, Qt.KeepAspectRatio)
            self.fit_mode = True

    def zoom_100(self):
        self.resetTransform()
        self.fit_mode = False

    def wheelEvent(self, event):
        self.fit_mode = False
        self.zoom_even(1.12 if event.angleDelta().y() > 0 else 1 / 1.12)

    def zoom_even(self, factor: float):
        self.scale(factor, factor)

    def mouseDoubleClickEvent(self, event):
        self.fit_now()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.fit_mode:
            self.fit_now()

    def percent(self) -> int:
        return max(1, int(round(self.transform().m11() * 100)))


class FigureViewer(QMainWindow):
    def __init__(self, host: "MainWindow"):
        super().__init__(host)
        self.host = host
        self.setObjectName("figureViewer")
        self.setWindowTitle("GMT 绘图 — 绘图结果")
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.resize(1180, 760)
        self.records: list[dict] = []
        self._job = None
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.title_bar = TitleBar(self, "绘图结果")
        outer.addWidget(self.title_bar)
        bar = QWidget()
        bar.setObjectName("toolBar")
        bar.setAttribute(Qt.WA_StyledBackground, True)
        brow = QHBoxLayout(bar)
        brow.setContentsMargins(8, 6, 8, 6)
        self.zoom_label = QLabel("100%")
        self.zoom_label.setMinimumWidth(52)
        fit = QPushButton("适应窗口")
        fit.setObjectName("tool")
        fit.setIcon(gmt_icons.icon("fit", 16, "#1f4e89"))
        fit.clicked.connect(self._fit)
        hundred = QPushButton("100%")
        hundred.setObjectName("tool")
        hundred.setIcon(gmt_icons.icon("view", 16, "#1f4e89"))
        hundred.clicked.connect(self._hundred)
        copy_b = QPushButton("复制图像")
        copy_b.setObjectName("tool")
        copy_b.setIcon(gmt_icons.icon("image", 16, "#1f4e89"))
        copy_b.clicked.connect(self._copy)
        folder = QPushButton("打开目录")
        folder.setObjectName("tool")
        folder.setIcon(gmt_icons.icon("open", 16, "#1f4e89"))
        folder.clicked.connect(self._folder)
        self.info_btn = QPushButton("图件信息")
        self.info_btn.setObjectName("tool")
        self.info_btn.setCheckable(True)
        self.info_btn.setChecked(True)
        self.info_btn.clicked.connect(self._toggle_info)
        for w in (QPushButton("－"), ):
            pass
        zin = QPushButton("＋")
        zout = QPushButton("－")
        zin.setObjectName("tool")
        zout.setObjectName("tool")
        zout.clicked.connect(lambda: self._zoom(1 / 1.12))
        zin.clicked.connect(lambda: self._zoom(1.12))
        brow.addWidget(zout)
        brow.addWidget(zin)
        brow.addWidget(self.zoom_label)
        brow.addWidget(hundred)
        brow.addWidget(fit)
        brow.addWidget(copy_b)
        brow.addWidget(folder)
        brow.addStretch(1)
        brow.addWidget(self.info_btn)
        outer.addWidget(bar)
        body = QSplitter()
        self.tabs = QTabWidget()
        self.tabs.setObjectName("figureTabs")
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self._close_tab)
        self.tabs.currentChanged.connect(self._tab_changed)
        self.info = QWidget()
        self.info.setMinimumWidth(280)
        self.info.setMaximumWidth(360)
        iv = QVBoxLayout(self.info)
        iv.setContentsMargins(16, 12, 16, 12)
        iv.addWidget(self._h("图件信息"))
        self.meta_name = self._meta(iv, "图名")
        self.meta_proj = self._meta(iv, "投影")
        self.meta_lon = self._meta(iv, "经度")
        self.meta_lat = self._meta(iv, "纬度")
        self.meta_w = self._meta(iv, "图宽")
        iv.addSpacing(12)
        iv.addWidget(self._h("导出当前图件"))
        iv.addWidget(QLabel("文件名"))
        self.name_edit = QLineEdit()
        iv.addWidget(self.name_edit)
        iv.addWidget(QLabel("PNG 分辨率"))
        self.dpi = QComboBox()
        self.dpi.setObjectName("dpiChoice")
        self.dpi.addItems(["150 dpi", "300 dpi", "600 dpi", "自定义"])
        self.dpi.setCurrentIndex(1)
        iv.addWidget(self.dpi)
        self.export_png = QPushButton("导出 PNG")
        self.export_png.setObjectName("exportPng")
        self.export_pdf = QPushButton("导出 PDF")
        self.export_pdf.setObjectName("exportPdf")
        self.export_png.clicked.connect(lambda: self.export("png"))
        self.export_pdf.clicked.connect(lambda: self.export("pdf"))
        iv.addWidget(self.export_png)
        iv.addWidget(self.export_pdf)
        note = QLabel("PDF 保留原始矢量图层")
        note.setObjectName("hint")
        iv.addWidget(note)
        iv.addStretch(1)
        body.addWidget(self.tabs)
        body.addWidget(self.info)
        body.setSizes([860, 300])
        outer.addWidget(body, 1)
        self.setStatusBar(QStatusBar())
        self.st_left = QLabel("还没有图件")
        self.st_right = QLabel("")
        self.statusBar().addWidget(self.st_left, 1)
        self.statusBar().addPermanentWidget(self.st_right)
        self.setStyleSheet(_STYLE + """
            QPushButton#exportPng { background:#2f6fed; color:white; border:0; border-radius:6px; padding:8px; }
            QPushButton#exportPdf { background:#fff; color:#2f6fed; border:1px solid #2f6fed; border-radius:6px; padding:8px; }
        """)

    def _toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def nativeEvent(self, eventType, message):
        hit = frameless_hit(self, eventType, message)
        if hit:
            return hit
        return super().nativeEvent(eventType, message)

    def _h(self, text: str) -> QLabel:
        lab = QLabel(text)
        lab.setObjectName("section")
        return lab

    def _meta(self, layout, name: str) -> QLabel:
        row = QHBoxLayout()
        k = QLabel(name)
        k.setObjectName("hint")
        k.setMinimumWidth(48)
        v = QLabel("—")
        v.setWordWrap(True)
        row.addWidget(k)
        row.addWidget(v, 1)
        layout.addLayout(row)
        return v

    def add_figure(self, rec: dict):
        view = FigureView()
        png = (rec.get("paths") or {}).get("png")
        if png and Path(png).is_file():
            view.set_image(png)
        else:
            view.scene().addText(rec.get("error") or "这张图没有 PNG")
        title = rec.get("name") or "图件"
        if rec.get("preview_only"):
            title = f"{title}  预览 120 dpi"
        else:
            title = f"{title}  {rec.get('dpi') or ''} dpi"
        existing = [self.tabs.tabText(i) for i in range(self.tabs.count())]
        if title in existing:
            title = f"{title} {rec.get('job_id', '')[-4:]}"
        rec = dict(rec)
        rec["tab"] = title
        self.records.append(rec)
        self.tabs.addTab(view, title)
        self.tabs.setCurrentIndex(self.tabs.count() - 1)
        self._fill_info(rec)
        self.show()
        self.raise_()
        self.activateWindow()

    def _current(self) -> dict | None:
        i = self.tabs.currentIndex()
        if 0 <= i < len(self.records):
            return self.records[i]
        return None

    def _view(self) -> FigureView | None:
        w = self.tabs.currentWidget()
        return w if isinstance(w, FigureView) else None

    def _tab_changed(self, index: int):
        if 0 <= index < len(self.records):
            self._fill_info(self.records[index])
        view = self._view()
        self.zoom_label.setText(f"{view.percent()}%" if view else "")
        self.st_left.setText(f"图件 {index + 1}/{max(1, self.tabs.count())}" if self.tabs.count() else "还没有图件")

    def _fill_info(self, rec: dict):
        snap = rec.get("snapshot") or {}
        fields = {}
        for n in snap.get("nodes") or []:
            if n.get("module") in ("grdimage", "grdview", "grdcontour"):
                fields = n.get("fields") or {}
                break
        self.meta_name.setText(rec.get("name") or "—")
        code = (fields.get("proj_code") or "").upper()
        try:
            jval = gmt_modules_ext.projection_arg(fields)[0] if code else ""
        except Exception:
            jval = ""
        jval = jval or fields.get("opt_J") or ""
        self.meta_proj.setText((PROJ_NAME.get(code, "") + ("  -J" + jval if jval else "")).strip() or "—")
        if all(fields.get(k) for k in ("region_w", "region_e", "region_s", "region_n")):
            self.meta_lon.setText(f"{_hem_lon(fields['region_w'])} – {_hem_lon(fields['region_e'])}")
            self.meta_lat.setText(f"{_hem_lat(fields['region_s'])} – {_hem_lat(fields['region_n'])}")
        elif fields.get("opt_R"):
            parts = str(fields["opt_R"]).split("/")
            if len(parts) == 4:
                self.meta_lon.setText(f"{_hem_lon(parts[0])} – {_hem_lon(parts[1])}")
                self.meta_lat.setText(f"{_hem_lat(parts[2])} – {_hem_lat(parts[3])}")
        else:
            self.meta_lon.setText("—")
            self.meta_lat.setText("—")
        width = fields.get("width_cm") or ""
        self.meta_w.setText(f"{width} cm" if width else "—")
        self.name_edit.setText(rec.get("tab") or rec.get("name") or "")
        self.st_right.setText("适应窗口" if (self._view() and self._view().fit_mode) else "")

    def _fit(self):
        view = self._view()
        if view:
            view.fit_now()
            self.zoom_label.setText(f"{view.percent()}%")
            self.st_right.setText("适应窗口")

    def _hundred(self):
        view = self._view()
        if view:
            view.zoom_100()
            self.zoom_label.setText("100%")
            self.st_right.setText("")

    def _zoom(self, factor: float):
        view = self._view()
        if view:
            view.fit_mode = False
            view.scale(factor, factor)
            self.zoom_label.setText(f"{view.percent()}%")

    def _copy(self):
        rec = self._current()
        png = (rec or {}).get("paths", {}).get("png")
        if png and Path(png).is_file():
            QApplication.clipboard().setPixmap(QPixmap(png))
            self.st_left.setText("已复制到剪贴板")

    def _folder(self):
        rec = self._current()
        png = (rec or {}).get("paths", {}).get("png") or (rec or {}).get("paths", {}).get("pdf")
        if png and Path(png).is_file():
            os.startfile(str(Path(png).parent))

    def _toggle_info(self):
        self.info.setVisible(self.info_btn.isChecked())

    def _close_tab(self, index: int):
        if 0 <= index < len(self.records):
            self.records.pop(index)
        self.tabs.blockSignals(True)
        self.tabs.removeTab(index)
        self.tabs.blockSignals(False)
        if self.tabs.count() == 0:
            for lab in (self.meta_name, self.meta_proj, self.meta_lon, self.meta_lat, self.meta_w):
                lab.setText("—")
            self.name_edit.setText("")
            self.zoom_label.setText("")
            self.st_left.setText("还没有图件")
            return
        self._tab_changed(self.tabs.currentIndex())

    def _chosen_dpi(self, rec: dict) -> int | None:
        text = self.dpi.currentText()
        if text == "自定义":
            from PyQt5.QtWidgets import QInputDialog
            cap = 1200 if rec.get("engine") == "classic" else 600
            val, ok = QInputDialog.getInt(self, "PNG 分辨率", f"dpi（72–{cap}）", 300, 72, cap, 1)
            return val if ok else None
        return int(text.split()[0])

    def export(self, fmt: str):
        rec = self._current()
        if not rec:
            QMessageBox.information(self, "导出", "没有正在看的图。")
            return
        paths = rec.get("paths") or {}
        if fmt == "pdf":
            src = paths.get("pdf")
            if not src or not Path(src).is_file():
                QMessageBox.information(self, "导出", "这张图没有 GMT 生成的 PDF，不能改扩展名充数。")
                return
            self._save_copy(src, "pdf", rec)
            return
        if fmt != "png":
            return
        src = paths.get("png")
        if not src or not Path(src).is_file():
            QMessageBox.information(self, "导出", "这张图没有 PNG。")
            return
        dpi = self._chosen_dpi(rec)
        if dpi is None:
            return
        if int(dpi) == int(rec.get("dpi") or 0):
            self._save_copy(src, "png", rec)
            return
        cached = (rec.get("renders") or {}).get(str(dpi))
        if cached and Path(cached).is_file():
            self._save_copy(cached, "png", rec)
            return
        self._rerender(rec, dpi)

    def _save_copy(self, src: str, fmt: str, rec: dict):
        base = self.name_edit.text().strip() or rec.get("name") or "图件"
        base = re.sub(r'[<>:"/\\|?*]+', "_", base)
        folder = str(Path(src).parent)
        path, _ = QFileDialog.getSaveFileName(self, "导出图件", str(Path(folder) / f"{base}.{fmt}"), "PNG (*.png)" if fmt == "png" else "PDF (*.pdf)")
        if not path:
            self.st_left.setText("已取消导出")
            return
        dest = Path(path)
        if dest.suffix.lower() != "." + fmt:
            dest = dest.with_suffix("." + fmt)
        if dest.exists():
            ans = QMessageBox.question(self, "导出", f"{dest.name} 已存在，要覆盖吗？")
            if ans != QMessageBox.Yes:
                self.st_left.setText("已取消导出")
                return
        try:
            gmt_modules_ext.atomic_replace_copy(Path(src), dest)
        except Exception as exc:
            QMessageBox.warning(self, "导出", f"没能写入 {dest}\n{exc}")
            return
        self.st_left.setText("已导出 " + dest.name)

    def _rerender(self, rec: dict, dpi: int):
        if self._job and self._job.isRunning():
            self.st_left.setText("正在出图，请稍候")
            return
        cap = 1200 if rec.get("engine") == "classic" else 600
        if dpi > cap:
            dpi = cap
            self.st_left.setText(f"这条路径最高 {cap} dpi，已按 {cap} 重绘")
        cancel = __import__("threading").Event()
        server.CANCEL = cancel

        def call():
            if rec.get("engine") == "classic":
                fields = dict(rec.get("classic_fields") or {})
                fields["dpi"] = str(dpi)
                fields["fmt_png"] = "1"
                fields["fmt_pdf"] = "1"
                return server.build_plot(fields, {})
            snap = copy.deepcopy(rec.get("snapshot") or {})
            snap["dpi"] = dpi
            snap["name"] = (snap.get("name") or "图") + f"_{dpi}"
            return gmt_modules_ext.run_workflow(_ctx(cancel), snap)

        self.export_png.setEnabled(False)
        self.st_left.setText(f"正在按 {dpi} dpi 重新出图")
        self._pending = (rec, dpi)
        self._job = JobThread("rerender", {"call": call}, cancel)
        self._job.done.connect(self._rerender_done)
        self._job.start()

    def _rerender_done(self, res: dict):
        self.export_png.setEnabled(True)
        rec, dpi = self._pending
        if not any(r is rec for r in self.records):
            self.st_left.setText("那张图已经关掉，重绘结果没有导出")
            return
        if not res.get("ok"):
            QMessageBox.warning(self, "导出", "按新分辨率重绘失败：\n" + str(res.get("error") or ""))
            return
        paths = res.get("paths") or {}
        png = paths.get("png")
        if not png:
            figs = res.get("figures") or []
            if figs:
                png = (figs[-1].get("paths") or {}).get("png")
        if not png or not Path(png).is_file():
            QMessageBox.warning(self, "导出", "重绘结束但没有 PNG。")
            return
        rec.setdefault("renders", {})[str(dpi)] = png
        self._save_copy(png, "png", rec)

    def has_figures(self) -> bool:
        return bool(self.records)


class ClassicDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("经典成图")
        self.setMinimumWidth(420)
        form = QFormLayout(self)
        self.source = QComboBox()
        self.source.addItem("内置地形", "demo")
        self.source.addItem("本机文件", "path")
        self.path = QLineEdit()
        browse = QPushButton("浏览…")
        browse.clicked.connect(self._browse)
        row = QHBoxLayout()
        row.addWidget(self.path)
        row.addWidget(browse)
        wrap = QWidget()
        wrap.setLayout(row)
        self.proj = QComboBox()
        for code, label in PROJS:
            if code in ("M", "Q", "W", "N", "L"):
                self.proj.addItem(label, code)
        self.width = QLineEdit("15")
        self.west, self.east, self.south, self.north = QLineEdit(), QLineEdit(), QLineEdit(), QLineEdit()
        self.cpt = QLineEdit("geo")
        self.coast = QCheckBox("海岸线")
        self.coast.setChecked(True)
        self.bar = QCheckBox("色标条")
        self.bar.setChecked(True)
        self.title = QLineEdit()
        self.dpi = QSpinBox()
        self.dpi.setRange(72, 1200)
        self.dpi.setValue(160)
        form.addRow("数据", self.source)
        form.addRow("路径", wrap)
        form.addRow("投影", self.proj)
        form.addRow("图宽 cm", self.width)
        self.lambert = {}
        for key, label in (("lon0","中央经线 °"),("lat0","原点纬度 °"),("lat1","第一标准纬线 °"),("lat2","第二标准纬线 °")):
            self.lambert[key] = QLineEdit()
            form.addRow(label, self.lambert[key])

        def update_fields():
            for field in self.lambert.values():
                for widget in (field, form.labelForField(field)):
                    widget.setVisible(self.proj.currentData() == "L")
        self.proj.currentIndexChanged.connect(update_fields)
        update_fields()
        box = QHBoxLayout()
        for w, name in ((self.west, "西"), (self.east, "东"), (self.south, "南"), (self.north, "北")):
            w.setPlaceholderText(name)
            box.addWidget(w)
        region = QWidget()
        region.setLayout(box)
        form.addRow("范围", region)
        form.addRow("色标", self.cpt)
        form.addRow("", self.coast)
        form.addRow("", self.bar)
        form.addRow("标题", self.title)
        form.addRow("dpi", self.dpi)
        buttons = QHBoxLayout()
        go = QPushButton("出图")
        go.clicked.connect(self.accept)
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(go)
        buttons.addWidget(cancel)
        form.addRow(buttons)
        self.hint = QPlainTextEdit()
        self.hint.setReadOnly(True)
        self.hint.setMaximumHeight(130)
        self.hint.hide()
        form.addRow(self.hint)

        def bind(widget, text):
            def reveal(*args):
                self.hint.setPlainText(text)
                self.hint.show()
            for w in [widget, form.labelForField(widget), *widget.findChildren(QWidget)]:
                if w:
                    w.setContextMenuPolicy(Qt.CustomContextMenu)
                    w.customContextMenuRequested.connect(reveal)
                    shortcut = QShortcut(QKeySequence("F1"), w)
                    shortcut.setContext(Qt.WidgetShortcut)
                    shortcut.activated.connect(reveal)

        bind(self.source, "内置地形使用随程序提供的数据。选本机文件后点浏览，指定网格或 XYZ 表。")
        bind(wrap, help_text("grdimage", None, "infile_path"))
        bind(self.proj, help_text("grdimage", "J", "proj_code"))
        bind(self.width, help_text("grdimage", "J", "width_cm"))
        for key, field in self.lambert.items():
            bind(field, help_text("grdimage", "J", "proj_" + key))
        bind(form.labelForField(region), help_text("grdimage", "R"))
        for key, field in zip("wesn", (self.west,self.east,self.south,self.north)):
            bind(field, help_text("grdimage", "R", "region_" + key))
        bind(self.cpt, help_text("grdimage", "C"))
        bind(self.coast, "勾选后叠加海岸线，便于区分海陆。取消后只隐藏线条，网格值不变。")
        bind(self.bar, "勾选后画出颜色对应的数值范围，便于读图。取消不改变底图配色。")
        bind(self.title, "填图件标题，例如西太平洋水深。留空不显示标题。请核对 PDF 中文字形。")
        bind(self.dpi, "每英寸像素数，范围 72 到 1200。由 150 调到 300 时，固定纸面宽度下像素宽度约翻倍。")

    def accept(self):
        if self.proj.currentData() == "L":
            params = {"proj_" + k:v.text().strip() for k,v in self.lambert.items()}
            _, errors = gmt_modules_ext.projection_arg(dict(params, proj_code="L", width_cm=self.width.text()))
            if errors:
                self.hint.setPlainText("、".join(errors))
                self.hint.show()
                return
        super().accept()

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择数据", str(_root()))
        if path:
            self.path.setText(path)
            self.source.setCurrentIndex(1)

    def fields(self) -> dict:
        return {
            **({k:v.text().strip() for k,v in self.lambert.items()} if self.proj.currentData()=="L" else {}),
            "source": self.source.currentData(), "path": self.path.text().strip(), "kind": "auto",
            "spacing": "0.1", "xyz_method": "blockmedian", "proj": self.proj.currentData(),
            "width": self.width.text().strip() or "15", "west": self.west.text().strip(),
            "east": self.east.text().strip(), "south": self.south.text().strip(), "north": self.north.text().strip(),
            "cpt": self.cpt.text().strip() or "geo", "continuous": "1",
            "coast": "1" if self.coast.isChecked() else "0", "colorbar": "1" if self.bar.isChecked() else "0",
            "borders": "0", "coast_res": "l", "frame": "af", "title": self.title.text().strip(),
            "fmt_png": "1", "fmt_pdf": "1", "dpi": str(self.dpi.value()),
        }


_STYLE = """
QMainWindow { background: #f3f4f6; }
QLabel { background: transparent; color: #1f2328; }
QWidget#titleBar { background: #3a4350; }
QLabel#appTitle { color: #f5f6f8; font-size: 13px; }
QPushButton#menuBtn { background: transparent; color: #e8eaed; border: 0; padding: 6px 10px; }
QPushButton#menuBtn:hover { background: #4a5462; }
QPushButton#winBtn { background: transparent; color: #e8eaed; border: 0; }
QPushButton#winBtn:hover { background: #4a5462; }
QPushButton#winClose { background: transparent; color: #e8eaed; border: 0; }
QPushButton#winClose:hover { background: #c42b1c; color: white; }
QWidget#toolBar, QWidget#side, QScrollArea, QTreeWidget { background: #ffffff; }
QWidget#toolBar { border-bottom: 1px solid #e6e8eb; }
QPushButton#tool { background: transparent; color: #1f2328; border: 0; border-radius: 6px; padding: 4px 8px; }
QPushButton#tool:hover { background: #f2f4f7; }
QPushButton#tool:disabled { color: #b0b6bf; }
QPushButton#primary { background: #2f6fed; color: white; border: 0; border-radius: 6px; padding: 5px 14px; }
QPushButton#primary:disabled { background: #b9c8ee; color: white; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit {
    background: #fff; border: 1px solid #e1e4e8; border-radius: 6px; padding: 4px 8px; color: #1f2328; }
QTreeWidget { border: 0; outline: 0; }
QTreeWidget::item { height: 26px; }
QTreeWidget::item:selected { background: #e8f1ff; color: #1a56d6; }
QTabWidget::pane { border: 0; background: #f3f5f8; }
QTabBar::tab { background: transparent; color: #5c6570; padding: 8px 12px; }
QTabBar::tab:selected { color: #2f6fed; border-bottom: 2px solid #2f6fed; }
QStatusBar { background: #fff; color: #5c6570; border-top: 1px solid #e6e8eb; }
QSplitter::handle { background: #e6e8eb; }
QLabel#section { color: #6b7280; font-weight: 600; }
QLabel#hint { color: #526778; }
QWidget#paramSheet { background: #f2f5f8; }
QFrame#option { background: #ffffff; border: 1px solid #dce3eb; border-radius: 7px; }
QLabel#flag { font-family: Consolas, monospace; font-weight: bold; padding: 2px 5px; color: #135a86; background: #e6f1fa; border-radius: 4px; }
QLabel#optionTitle { color: #19344c; font-weight: 600; }
QLabel#detail { color: #455d70; }
QPushButton#guide { border: none; color: #14628a; padding: 2px; background: transparent; }
QPushButton#guide:hover { color: #004d77; text-decoration: underline; }
QPushButton#pick { padding: 3px 6px; color: #195974; background: #eef6f8; border: 1px solid #d6e8ed; border-radius: 4px; }
QPushButton#pick:hover { background: #d7ebf3; }
QPushButton#pick:checked { color: white; background: #126485; border-color: #126485; }
QLabel#invalid { color: #aa341e; }
QLineEdit:focus, QComboBox:focus { border: 1px solid #25799d; }
QLineEdit#optValue { padding: 5px 7px; border: 1px solid #cbd7e1; background: #fbfcfe; }
QLineEdit#optValue:focus { border: 1px solid #167ba5; background: white; }
QWidget#paramCard { background: #f7f8fa; border: 1px solid #e6e8eb; border-radius: 8px; }
QLabel#fieldLabel { color: #374151; }
QListWidget#cptList::item { height: 24px; padding: 2px 4px; }

QWidget#hud { background: #ffffff; border: 1px solid #e6e8eb; border-radius: 6px; }
QWidget#minimap { background: transparent; }
QListWidget { border: 0; background: #fff; }
"""


def ramp_pixmap(samples: list, width: int = 168, height: int = 14) -> QPixmap:
    pix = QPixmap(width, height)
    if not samples:
        pix.fill(QColor("#d1d5db"))
        return pix
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    for x in range(width):
        col = samples[min(len(samples) - 1, int(x * len(samples) / width))]
        painter.setPen(QColor(int(col[0]), int(col[1]), int(col[2])))
        painter.drawLine(x, 0, x, height)
    painter.end()
    return pix


class CptField(QWidget):
    def __init__(self, host: "MainWindow", node: FlowNode):
        super().__init__()
        self.host = host
        self.node = node
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索色标名")
        self.group = QComboBox()
        self.group.addItem("全部分类", "")
        self.list = QListWidget()
        self.list.setObjectName("cptList")
        self.list.setIconSize(QSize(96, 14))
        self.list.setFixedHeight(188)
        self.bar = QLabel()
        self.bar.setFixedHeight(16)
        self.current = QLabel("")
        self.current.setWordWrap(True)
        self.current.setObjectName("hint")
        row = QHBoxLayout()
        imp = QPushButton("导入 CPT")
        imp.setObjectName("tool")
        imp.setIcon(gmt_icons.icon("open", 16, "#1f4e89"))
        imp.clicked.connect(self._import)
        row.addWidget(imp)
        row.addStretch(1)
        lay.addWidget(self.search)
        lay.addWidget(self.group)
        lay.addWidget(self.list)
        lay.addWidget(self.bar)
        lay.addWidget(self.current)
        lay.addLayout(row)
        self._items = cpt_colors.library(_root())
        groups = []
        for item in self._items:
            if item["group"] not in groups:
                groups.append(item["group"])
        for name in groups:
            self.group.addItem(name, name)
        self.search.textChanged.connect(self._fill)
        self.group.currentIndexChanged.connect(self._fill)
        self.list.itemClicked.connect(self._pick)
        self._fill()
        current = node.fields.get("cpt_name") or node.fields.get("opt_C") or ""
        self._show(current)

    def _fill(self):
        query = self.search.text().strip().lower()
        group = self.group.currentData() or ""
        self.list.clear()
        for item in self._items:
            if group and item["group"] != group:
                continue
            blob = (item["name"] + " " + item["value"] + " " + item["group"]).lower()
            if query and query not in blob:
                continue
            icon = QIcon(ramp_pixmap(item["samples"], 96, 14))
            row = QListWidgetItem(icon, f"{item['name']}    {item.get('source') or ''}    {item['group']}")
            row.setData(Qt.UserRole, item["value"])
            self.list.addItem(row)

    def _pick(self, item: QListWidgetItem):
        value = item.data(Qt.UserRole)
        self._show(value)
        self.host._set_cpt(self.node, value)

    def _show(self, value: str):
        found = cpt_colors.find(_root(), value) if value else None
        if found:
            self.bar.setPixmap(ramp_pixmap(found["samples"], 280, 28))
            extra = found.get("zrange") or ""
            self.current.setText(f"{found.get('source') or ''}  {found['value']}  ·  {found['stops']} 个色段" + (f"  ·  {extra}" if extra else ""))
        elif value:
            self.bar.setPixmap(ramp_pixmap([], 220, 14))
            self.current.setText(f"外部色标 · {value}")
        else:
            self.bar.setPixmap(ramp_pixmap([], 220, 14))
            self.current.setText("还没有选择色标")

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(self, "导入 CPT", str(_root()), "CPT (*.cpt)")
        if not path:
            return
        try:
            item = cpt_colors.import_cpt(Path(path), _root())
        except FileExistsError as exc:
            answer = QMessageBox.question(self, "GMT 绘图", str(exc) + "\n\n替换现有文件？")
            if answer != QMessageBox.Yes:
                return
            try:
                item = cpt_colors.import_cpt(Path(path), _root(), replace=True)
            except Exception as exc2:
                QMessageBox.warning(self, "GMT 绘图", str(exc2))
                return
        except Exception as exc:
            QMessageBox.warning(self, "GMT 绘图", str(exc))
            return
        self._items = cpt_colors.library(_root())
        if self.group.findData("自定义") < 0:
            self.group.addItem("自定义", "自定义")
        self.group.setCurrentIndex(self.group.findData("自定义"))
        self.search.setText(item["name"])
        self._fill()
        self._show(item["value"])
        self.host._set_cpt(self.node, item["value"])


class GmtHighlighter(QSyntaxHighlighter):
    def __init__(self, doc):
        super().__init__(doc)
        self.note = QTextCharFormat()
        self.note.setForeground(QColor("#6b7280"))
        self.cmd = QTextCharFormat()
        self.cmd.setForeground(QColor("#1d4ed8"))
        self.cmd.setFontWeight(QFont.Bold)
        self.flag = QTextCharFormat()
        self.flag.setForeground(QColor("#b45309"))

    def highlightBlock(self, text: str):
        if text.strip().startswith("#"):
            self.setFormat(0, len(text), self.note)
            return
        for word in ("gmt begin", "gmt end", "gmt "):
            pass
        if text.strip().startswith("gmt"):
            self.setFormat(text.find("gmt"), 3, self.cmd)
        for match in re.finditer(r"(^|\s)(-[A-Za-z])", text):
            self.setFormat(match.start(2), 2, self.flag)


class ScriptWindow(QMainWindow):
    def __init__(self, host: "MainWindow"):
        super().__init__(host)
        self.host = host
        self.setWindowTitle("GMT 代码预览")
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.resize(760, 560)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(TitleBar(self, "代码预览"))
        bar = QWidget()
        bar.setObjectName("toolBar")
        bar.setAttribute(Qt.WA_StyledBackground, True)
        row = QHBoxLayout(bar)
        row.setContentsMargins(8, 6, 8, 6)
        refresh = QPushButton("刷新")
        refresh.setObjectName("tool")
        refresh.setIcon(gmt_icons.icon("redo", 16, "#1f4e89"))
        refresh.clicked.connect(self.refresh)
        copy_b = QPushButton("复制")
        copy_b.setObjectName("tool")
        copy_b.setIcon(gmt_icons.icon("code", 16, "#1f4e89"))
        copy_b.clicked.connect(self.copy_text)
        save_b = QPushButton("保存脚本")
        save_b.setObjectName("tool")
        save_b.setIcon(gmt_icons.icon("save", 16, "#1f4e89"))
        save_b.clicked.connect(self.save_text)
        row.addWidget(refresh)
        row.addWidget(copy_b)
        row.addWidget(save_b)
        row.addStretch(1)
        outer.addWidget(bar)
        self.edit = QPlainTextEdit()
        self.edit.setReadOnly(True)
        self.edit.setFont(QFont("Consolas", 11))
        self.highlighter = GmtHighlighter(self.edit.document())
        outer.addWidget(self.edit, 1)
        self.setStyleSheet(_STYLE)

    def _toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def nativeEvent(self, eventType, message):
        hit = frameless_hit(self, eventType, message)
        if hit:
            return hit
        return super().nativeEvent(eventType, message)

    def refresh(self):
        text = gmt_modules_ext.workflow_script(_ctx(), self.host.snapshot())
        self.edit.setPlainText(text)

    def copy_text(self):
        QApplication.clipboard().setText(self.edit.toPlainText())

    def save_text(self):
        path, _ = QFileDialog.getSaveFileName(self, "保存 GMT 脚本", str(_root() / "output" / "workflow.gmt"), "GMT 脚本 (*.gmt *.sh)")
        if not path:
            return
        dest = Path(path)
        assets = dest.with_name("inputs_" + uuid.uuid4().hex[:10])
        try:
            assets.mkdir()
            script = gmt_modules_ext.workflow_script(_ctx(), self.host.snapshot(), assets=assets)
            if not any(assets.iterdir()):
                assets.rmdir()
            dest.write_text(script, encoding="utf-8", newline="\n")
            self.edit.setPlainText(script)
        except (OSError, ValueError, RuntimeError) as exc:
            QMessageBox.warning(self, "保存脚本失败", str(exc))


ALIASES = {"pscoast": "coast", "psscale": "colorbar", "psxy": "plot",
           "psxyz": "plot3d", "psbasemap": "basemap", "pstext": "text",
           "pslegend": "legend", "psclip": "clip", "pscontour": "contour",
           "pshistogram": "histogram", "psimage": "image", "psrose": "rose",
           "pswiggle": "wiggle", "psmask": "mask", "pssolar": "solar"}


class HelpWindow(QMainWindow):
    def __init__(self, host: "MainWindow"):
        super().__init__(host)
        self.setWindowTitle("参数说明")
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.resize(640, 520)
        self.setAttribute(Qt.WA_DeleteOnClose, False)
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(TitleBar(self, "说明"))
        bar = QHBoxLayout()
        bar.setContentsMargins(8, 6, 8, 2)
        self.find = QLineEdit()
        self.find.setPlaceholderText("查模块或参数，如 grdimage 或 coast -C")
        self.find.returnPressed.connect(self._lookup)
        self.pin = QCheckBox("固定在最前")
        self.pin.toggled.connect(self._pin)
        bar.addWidget(self.find, 1)
        bar.addWidget(self.pin)
        outer.addLayout(bar)
        self.edit = QPlainTextEdit()
        self.edit.setReadOnly(True)
        outer.addWidget(self.edit, 1)
        self.setStyleSheet(_STYLE)

    def _pin(self, on: bool):
        self.setWindowFlag(Qt.WindowStaysOnTopHint, on)
        self.show()

    def _lookup(self):
        parts = self.find.text().replace("-", " ").split()
        if not parts:
            return
        name = ALIASES.get(parts[0].lower(), parts[0])
        if gmt_semantics.module(name) is None:
            hits = [n for n in gmt_semantics._mods() if name.lower() in n.lower()
                    or name in (gmt_semantics.module_help(n).get("cn") or "")]
            if not hits:
                self.show_text(f"没有找到「{name}」。可以输入英文模块名（如 grdimage）或中文名的一部分（如 等值线）。")
                return
            if len(hits) > 1 and len(parts) == 1:
                self.show_text("找到多个模块，输入完整名称查看：\n" + "\n".join(
                    f"{n}  {gmt_semantics.module_help(n).get('cn', '')}" for n in sorted(hits)))
                return
            name = hits[0]
        flag = parts[1][:1] if len(parts) > 1 else None
        self.show_text(help_text(name, flag))

    def _toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def nativeEvent(self, eventType, message):
        hit = frameless_hit(self, eventType, message)
        if hit:
            return hit
        return super().nativeEvent(eventType, message)

    def show_text(self, text: str):
        self.edit.setPlainText(text)
        self.show()
        self.raise_()
        self.activateWindow()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setObjectName("mainWindow")
        self.setWindowTitle("GMT 绘图")
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.resize(1440, 860)
        self.setMinimumSize(980, 640)
        icon = _icon_file()
        if icon:
            self.setWindowIcon(QIcon(str(icon)))
        self.nodes: list[FlowNode] = []
        self.edges: list[FlowEdge] = []
        self.node_items: dict[str, NodeItem] = {}
        self.edge_items: dict[str, EdgeItem] = {}
        self.sel_nodes: set[str] = set()
        self.sel_edge = ""
        self.seq = 0
        self.dpi_value = 160
        self._job = None
        self._cancel = None
        self._loading = False
        self._undo: list[str] = []
        self._redo: list[str] = []
        self._dirty = False
        self._job_flow = ""
        self._clip = None
        self._building = False
        self._allow_persist = "--selftest" not in sys.argv and not os.environ.get("GMT_APP_NO_PERSIST")
        self.prefs = _load_prefs()
        self.viewer = FigureViewer(self)
        self.script_win = ScriptWindow(self)
        self.help_win = HelpWindow(self)
        self._build()
        QShortcut(QKeySequence("F1"), self, self.help_under_cursor, context=Qt.ApplicationShortcut)
        self.setStyleSheet(_STYLE)
        self._fill_tree("")
        if "--selftest" in sys.argv or not self._allow_persist:
            self.load_terrain(False)
        elif not self._restore_session():
            saved = _root() / "last_flow.json"
            if saved.is_file():
                try:
                    old = json.loads(saved.read_text(encoding="utf-8"))
                    self._backup_if_ambiguous(saved, old)
                    self.load_snap(old, persist=False)
                except Exception:
                    self.load_terrain(False)
            else:
                self.load_terrain(False)
            self._set_dirty(False)
        if "--selftest" in sys.argv or not self._allow_persist:
            self._set_dirty(False)
        QTimer.singleShot(0, self._fill_version)
        QTimer.singleShot(0, self.fit)

    def _toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def nativeEvent(self, eventType, message):
        hit = frameless_hit(self, eventType, message)
        if hit:
            return hit
        return super().nativeEvent(eventType, message)

    def _build(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        self.title_bar = TitleBar(self)
        self._menus()
        root.addWidget(self.title_bar)
        bar = QWidget()
        bar.setObjectName("toolBar")
        bar.setAttribute(Qt.WA_StyledBackground, True)
        brow = QHBoxLayout(bar)
        brow.setContentsMargins(8, 4, 8, 4)
        brow.setSpacing(2)
        self._add_tool(brow, "新建", self.new_flow, "new")
        self._add_tool(brow, "打开", lambda: self.open_file(), "open")
        self._add_tool(brow, "保存", lambda: self.save(), "save")
        brow.addSpacing(8)
        self.btn_undo = self._add_tool(brow, "撤销", self.undo, "undo")
        self.btn_redo = self._add_tool(brow, "重做", self.redo, "redo")
        brow.addSpacing(8)
        self.btn_layout = self._add_tool(brow, "自动布局", self.auto_layout, "layout")
        self.btn_fit = self._add_tool(brow, "适应画布", self.fit, "fit")
        self.btn_code = self._add_tool(brow, "代码预览", self.open_script, "code")
        self.btn_preview = self._add_tool(brow, "全图预览", self.preview_figure, "preview")
        self.btn_more = QToolButton()
        self.btn_more.setText("···")
        self.btn_more.setPopupMode(QToolButton.InstantPopup)
        more = QMenu(self)
        more.addAction("自动布局", self.auto_layout)
        more.addAction("适应画布", self.fit)
        more.addAction("删除", self.delete_selection)
        self.btn_more.setMenu(more)
        self.btn_more.hide()
        brow.addWidget(self.btn_more)
        brow.addStretch(1)
        self.btn_to = self._add_tool(brow, "运行至所选", self.run_to, "run", "#1d4ed8")
        self.btn_run = QPushButton("运行全部")
        self.btn_run.setObjectName("primary")
        self.btn_run.setIcon(gmt_icons.icon("run", 16, "#ffffff"))
        self.btn_run.clicked.connect(self.run_flow)
        brow.addWidget(self.btn_run)
        self.btn_stop = self._add_tool(brow, "停止", self.stop_job, "stop", "#c4473a")
        self.btn_stop.setEnabled(False)
        self.btn_view = self._add_tool(brow, "查看结果", self.show_viewer, "view")
        root.addWidget(bar)

        self.split = QSplitter()
        left = QWidget()
        left.setObjectName("side")
        left.setAttribute(Qt.WA_StyledBackground, True)
        lv = QVBoxLayout(left)
        lv.setContentsMargins(12, 10, 8, 8)
        cap = QLabel("模块库")
        cap.setObjectName("section")
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索模块或命令")
        self.search.textChanged.connect(self._fill_tree)
        self.tree = ModTree()
        self.tree.setHeaderHidden(True)
        self.tree.setDragEnabled(True)
        self.tree.setDragDropMode(QTreeWidget.DragOnly)
        self.tree.itemClicked.connect(self._tree_click)
        self.tree.itemDoubleClicked.connect(self._tree_double)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._tree_menu)
        self.count_lab = QLabel("158 个模块")
        self.count_lab.setObjectName("hint")
        lv.addWidget(cap)
        lv.addWidget(self.search)
        lv.addWidget(self.tree, 1)
        lv.addWidget(self.count_lab)

        mid = QWidget()
        mv = QVBoxLayout(mid)
        mv.setContentsMargins(0, 0, 0, 0)
        mv.setSpacing(0)
        self.flow_tabs = QTabWidget()
        self.flow_tabs.setDocumentMode(True)
        self.flow_tabs.setTabsClosable(True)
        self.flow_tabs.tabCloseRequested.connect(self._close_flow)
        self.flow_tabs.currentChanged.connect(self._flow_changed)
        self.flow_tabs.tabBarDoubleClicked.connect(self._rename_flow)
        plus = QPushButton("+")
        plus.setObjectName("tool")
        plus.setFixedSize(28, 24)
        plus.clicked.connect(self._add_flow)
        self.flow_tabs.setCornerWidget(plus, Qt.TopRightCorner)
        self.canvas = Canvas(self)
        self.flows: list[dict] = [_blank_flow()]
        self._flow_guard = True
        self._flow_index = -1
        self.flow_tabs.addTab(QWidget(), "未命名")
        self._flow_guard = False
        self._flow_index = 0
        self._undo = self.flows[0]["undo"]
        self._redo = self.flows[0]["redo"]
        page = QWidget()
        pv = QVBoxLayout(page)
        pv.setContentsMargins(0, 0, 0, 0)
        pv.addWidget(self.flow_tabs)
        pv.addWidget(self.canvas, 1)
        mv.addWidget(page)

        right = QWidget()
        right.setObjectName("side")
        right.setAttribute(Qt.WA_StyledBackground, True)
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        head = QHBoxLayout()
        head.setContentsMargins(12, 8, 12, 0)
        self.param_icon = QLabel()
        self.param_title = QLabel("节点参数")
        self.param_title.setObjectName("section")
        self.star_btn = QPushButton("☆")
        self.star_btn.setObjectName("tool")
        self.star_btn.clicked.connect(self._toggle_fav)
        head.addWidget(self.param_icon)
        head.addWidget(self.param_title)
        head.addStretch(1)
        head.addWidget(self.star_btn)
        self.param_tabs = QTabWidget()
        self.common = QWidget()
        self.advanced = QWidget()
        self.command = QPlainTextEdit()
        self.command.setReadOnly(True)
        self.command.setObjectName("commandPreview")
        self.param_tabs.addTab(self._scroll(self.common), gmt_icons.icon("region", 16, "#1f4e89"), "常用")
        self.param_tabs.addTab(self._scroll(self.advanced), gmt_icons.icon("table", 16, "#1f4e89"), "格式")
        self.param_tabs.addTab(self.command, gmt_icons.icon("code", 16, "#1f4e89"), "命令")
        for sheet in (self.common, self.advanced):
            sheet.setObjectName("paramSheet")
            sheet.setAttribute(Qt.WA_StyledBackground)
        self.common_layout = QVBoxLayout(self.common)
        self.common_layout.setContentsMargins(12, 8, 12, 12)
        self.adv_layout = QVBoxLayout(self.advanced)
        self.adv_layout.setContentsMargins(12, 8, 12, 12)
        rv.addLayout(head)
        self.param_search = QLineEdit()
        self.param_search.setPlaceholderText("查找参数名或选项，如 节面、-T")
        self.param_search.setClearButtonEnabled(True)
        self.param_search.textChanged.connect(self._filter_params)
        rv.addWidget(self.param_search)
        rv.addWidget(self.param_tabs, 1)

        self.split.addWidget(left)
        self.split.addWidget(mid)
        self.split.addWidget(right)
        self.split.setSizes([226, 818, 396])
        self.split.setCollapsible(0, True)
        self.split.setCollapsible(2, True)
        root.addWidget(self.split, 1)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.outputs = QListWidget()
        self.outputs.itemDoubleClicked.connect(self._open_output)
        log_tabs = QTabWidget()
        log_tabs.addTab(self.log, "运行日志")
        log_tabs.addTab(self.outputs, "输出文件")
        self.log_panel = log_tabs
        self.log_panel.setMaximumHeight(180)
        self.log_panel.hide()
        root.addWidget(self.log_panel)

        self.setStatusBar(QStatusBar())
        self.st_gmt = QLabel("GMT")
        self.st_nodes = QLabel("0 个节点")
        self.st_run = QLabel("就绪")
        log_btn = QPushButton("运行日志")
        log_btn.setObjectName("tool")
        log_btn.clicked.connect(self._toggle_log)
        self.statusBar().addWidget(self.st_gmt)
        self.statusBar().addWidget(self.st_nodes)
        self.statusBar().addPermanentWidget(log_btn)
        self.statusBar().addPermanentWidget(self.st_run)
        self._show_empty()

    def _scroll(self, inner: QWidget) -> QScrollArea:
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setWidget(inner)
        sc.setFrameShape(QFrame.NoFrame)
        return sc

    def _add_tool(self, layout, text, slot, kind: str = "", color: str = "#374151") -> QPushButton:
        b = QPushButton(text)
        b.setObjectName("tool")
        if kind:
            b.setIcon(gmt_icons.icon(kind, 16, color))
        b.clicked.connect(slot)
        layout.addWidget(b)
        return b

    def _menus(self):
        file_m = QMenu(self)
        file_m.addAction("新建工作流页", self._add_flow)
        file_m.addAction("清空当前页", self.new_flow)
        file_m.addAction("打开…", lambda: self.open_file())
        file_m.addAction("保存\tCtrl+S", lambda: self.save())
        file_m.addAction("另存为…\tCtrl+Shift+S", lambda: self.save_as())
        file_m.addSeparator()
        file_m.addAction("经典成图", self.open_classic)
        file_m.addSeparator()
        file_m.addAction("退出", self.close)
        edit_m = QMenu(self)
        edit_m.addAction("撤销", self.undo)
        edit_m.addAction("重做", self.redo)
        edit_m.addAction("复制", self.copy_sel)
        edit_m.addAction("粘贴", self.paste_sel)
        edit_m.addAction("删除", self.delete_selection)
        view_m = QMenu(self)
        view_m.addAction("模块库", lambda: self._toggle_side(0))
        view_m.addAction("参数", lambda: self._toggle_side(2))
        view_m.addAction("运行日志", self._toggle_log)
        view_m.addAction("适应画布", self.fit)
        view_m.addAction("自动布局", self.auto_layout)
        flow_m = QMenu(self)
        flow_m.addAction("运行全部", self.run_flow)
        flow_m.addAction("运行至所选", self.run_to)
        flow_m.addAction("停止", self.stop_job)
        flow_m.addAction("查看结果", self.show_viewer)
        flow_m.addSeparator()
        flow_m.addAction("西太平洋地形", lambda: self.load_terrain(True))
        flow_m.addAction("裁剪后成像", lambda: self.load_cut(True))
        flow_m.addAction("串联图层", self.chain)
        help_m = QMenu(self)
        help_m.addAction("用户手册", lambda: self.show_manual("manual"))
        help_m.addAction("模块与参数索引", lambda: self.show_manual("index"))
        help_m.addAction("示例工程…", lambda: self.show_manual("examples"))
        help_m.addAction("快捷键与故障排查\tF1", lambda: self.show_manual("shortcuts"))
        help_m.addSeparator()
        help_m.addAction("关于", self._about)
        for text, menu in (("文件", file_m), ("编辑", edit_m), ("视图", view_m), ("工作流", flow_m), ("帮助", help_m)):
            self.title_bar.add_menu(text, menu)

    def show_manual(self, kind: str):
        if kind == "shortcuts":
            self.help_win.show_text(SHORTCUTS_TEXT)
            return
        docs = _root() / "docs"
        target = {"manual": docs / "用户手册.html", "index": docs / "模块与参数索引.html",
                  "examples": _root() / "examples"}[kind]
        if not target.exists():
            QMessageBox.warning(self, "GMT 绘图", f"没有找到 {target}。请保持程序文件夹完整。")
            return
        if kind == "examples":
            path, _ = QFileDialog.getOpenFileName(self, "打开示例工程", str(target), "工作流 (*.json)")
            if path:
                self.open_file(path)
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def _about(self):
        n = _catalog().get("module_count") or len(_catalog().get("modules") or [])
        QMessageBox.information(self, "GMT 绘图", f"桌面工作流\nGMT {server.gmt_version()}\n目录中的模块 {n} 个")

    def _toggle_side(self, index: int):
        sizes = self.split.sizes()
        sizes[index] = 0 if sizes[index] > 8 else (240 if index == 0 else 340)
        self.split.setSizes(sizes)

    def _toggle_log(self):
        self.log_panel.setVisible(not self.log_panel.isVisible())

    def _fill_version(self):
        ver = server.gmt_version()
        n = _catalog().get("module_count") or len(_catalog().get("modules") or [])
        self.st_gmt.setText(f"GMT {ver}")
        self.count_lab.setText(f"{n} 个模块")
        if not server.GMT:
            self.st_gmt.setText("未找到 GMT · 无法运行")
            self.st_gmt.setToolTip("请恢复程序旁的 gmt/bin/gmt.exe 和 gmt/share 后重启。仍可编辑及保存工程。")

    def _fill_tree(self, text: str = ""):
        query = (text if isinstance(text, str) else self.search.text()).strip().lower()
        self.tree.clear()
        mods = list(_catalog().get("modules") or [])
        by_cat: dict[str, list] = {}
        for m in mods:
            by_cat.setdefault(m.get("category") or "", []).append(m)

        def match(m):
            if not query:
                return True
            blob = " ".join([
                m.get("name") or "", _cn(m.get("name") or ""), m.get("title") or "",
                m.get("category_label") or "", KEYS.get(m.get("name") or "", ""),
            ]).lower()
            return query in blob or any(query in old and new == m["name"] for old, new in ALIASES.items())

        def add_mod(parent, m):
            if not match(m):
                return False
            item = QTreeWidgetItem([f"{_cn(m['name'])}    {m['name']}"])
            item.setData(0, Qt.UserRole, m["name"])
            item.setIcon(0, gmt_icons.icon(gmt_icons.module_kind(m["name"]), 16, "#1f4e89"))
            item.setToolTip(0, m.get("title") or m["name"])
            parent.addChild(item)
            return True

        fav = QTreeWidgetItem(["常用模块"])
        fav.setIcon(0, gmt_icons.icon("star", 16, "#b45309"))
        fav.setExpanded(True)
        shown = 0
        for name in self.prefs.get("favorites") or []:
            m = _mod(name)
            if m and add_mod(fav, m):
                shown += 1
        if fav.childCount():
            self.tree.addTopLevelItem(fav)
            fav.setExpanded(True)
        recent_names = [n for n in self.prefs.get("recent") or [] if n not in (self.prefs.get("favorites") or [])]
        if recent_names:
            rec = QTreeWidgetItem(["最近使用"])
            rec.setIcon(0, gmt_icons.icon("undo", 16, "#374151"))
            for name in recent_names[:8]:
                m = _mod(name)
                if m:
                    add_mod(rec, m)
            if rec.childCount():
                self.tree.addTopLevelItem(rec)
                rec.setExpanded(True)
        for _gid, label, cats in TASKS:
            top = QTreeWidgetItem([label])
            top.setIcon(0, gmt_icons.icon(gmt_icons.group_kind(label), 16, "#1f4e89"))
            for m in mods:
                if m.get("category") in cats:
                    add_mod(top, m)
            if top.childCount():
                self.tree.addTopLevelItem(top)
                top.setExpanded(bool(query) or label in ("网格处理", "地图绘制"))
        self.count_lab.setText(f"{len(mods)} 个模块")

    def _tree_click(self, item, _col):
        name = item.data(0, Qt.UserRole)
        if not name:
            return
        self.st_run.setText(f"{_cn(name)}  {name}")

    def _tree_double(self, item, _col):
        name = item.data(0, Qt.UserRole)
        if name:
            x, y = self._free_pos()
            self.add_node_user(name, x, y)

    def _free_pos(self) -> tuple[float, float]:
        center = self.canvas.mapToScene(self.canvas.viewport().rect().center())
        x, y = center.x() - 90, center.y() - 40
        for _ in range(24):
            if not any(abs(n.x - x) < 40 and abs(n.y - y) < 24 for n in self.nodes):
                return x, y
            x += 28
            y += 26
        return x, y

    def _remember_recent(self, name: str):
        recent = [name] + [n for n in self.prefs.get("recent") or [] if n != name]
        self.prefs["recent"] = recent[:8]
        _save_prefs(self.prefs)

    def add_node_user(self, name: str, x: float, y: float):
        self._push_undo()
        node = self.add_node(name, x, y, self._defaults(name))
        if node:
            self._remember_recent(name)
            self.select_node(node.id, False)
            self.touch()
            self._fill_tree(self.search.text())

    def _defaults(self, name: str) -> dict:
        fields = {"redirect_stdout": "1"}
        if name == "grdcut":
            fields.update({"region_w": "148", "region_e": "162", "region_s": "14", "region_n": "26", "infile_path": _sample_grid()})
        elif name == "grdimage":
            fields.update({"proj_code": "M", "width_cm": "12", "width_unit": "c", "cpt_name": "geo", "show_frame": "1", "hillshade": "0", "src_grid": "link"})
        elif name == "coast":
            fields.update({"pen_w": "0.5"})
        elif name == "colorbar":
            fields.update({"bar_pos": "bottom", "show_frame": "1"})
        elif name == "makecpt":
            fields.update({"cpt_name": "geo", "cpt_range": "-10000/2000"})
        elif name == "grdgradient":
            fields.update({"azimuth": "315"})
        elif name in SUBCMD:
            fields["subcmd"] = ""
        return fields

    def add_node(self, name: str, x: float, y: float, fields: dict | None = None, nid: str | None = None, seq: int | None = None) -> FlowNode | None:
        self.seq += 1
        node = FlowNode(name, x, y, fields, nid, self.seq if seq is None else int(seq))
        if seq is not None:
            self.seq = max(self.seq, int(seq))
        self.nodes.append(node)
        item = NodeItem(node)
        self.canvas.scene().addItem(item)
        self.node_items[node.id] = item
        self._status_counts()
        return node

    def add_edge(self, src: str, dst: str, src_port: str, dst_port: str, kind: str, eid: str | None = None) -> FlowEdge | None:
        if src == dst or not self.node_items.get(src) or not self.node_items.get(dst):
            return None
        if any(e.src == src and e.dst == dst and e.src_port == src_port and e.dst_port == dst_port for e in self.edges):
            return None
        edge = FlowEdge(src, dst, src_port, dst_port, kind, eid)
        self.edges.append(edge)
        item = EdgeItem(edge)
        self.canvas.scene().addItem(item)
        self.edge_items[edge.id] = item
        self.redraw_edges()
        return edge

    def redraw_edges(self):
        for edge in self.edges:
            item = self.edge_items.get(edge.id)
            a = self.node_items.get(edge.src)
            b = self.node_items.get(edge.dst)
            if item and a and b:
                item.retie(a.port_scene(edge.src_port, "out"), b.port_scene(edge.dst_port, "in"))

    def detach_edge(self, eid: str):
        item = self.edge_items.pop(eid, None)
        if item:
            self.canvas.scene().removeItem(item)
        self.edges = [e for e in self.edges if e.id != eid]
        if self.sel_edge == eid:
            self.sel_edge = ""
        self.touch()

    def finish_wire(self, wire: dict, pos: QPointF, snap: dict | None = None):
        hold = wire.get("hold_edge") or ""
        target = None
        hit = None
        if snap and snap.get("side") == "in":
            target = snap.get("item")
            hit = snap
        if not target or not hit:
            if hold:
                self._explain("没有接到新的端口，原来的连线保留。")
            else:
                self._explain("没有接到输入端口。请拖到左侧圆点上，靠近时会吸过去。")
            return
        if target.node.id == wire["src"]:
            self._explain("不能把节点连到自己" + ("，原来的连线保留。" if hold else ""))
            return
        src_node = self._node(wire["src"])
        if not src_node:
            return
        src_mod, dst_mod = _mod(src_node.module), _mod(target.node.module)
        sp = next((p for p in gmt_modules_ext.module_ports(src_mod)["out"] if p["id"] == wire["port"]), None)
        dp = next((p for p in gmt_modules_ext.module_ports(dst_mod)["in"] if p["id"] == hit["id"]), None)
        if not sp or not dp or sp["type"] != dp["type"]:
            left = TYPE_ZH.get(sp["type"], "输出") if sp else "输出"
            right = TYPE_ZH.get(dp["type"], "输入") if dp else "输入"
            kept = "原来的连线保留。" if hold else ""
            self._explain(f"{_cn(src_node.module)} 的{sp['label'] if sp else '输出'}是{left}，不能接到 {_cn(target.node.module)} 的{dp['label'] if dp else '输入'}（{right}）。{kept}")
            return
        same = hold and any(e.id == hold and e.dst == target.node.id and e.dst_port == dp["id"] for e in self.edges)
        if same:
            self.st_run.setText("仍接在原来的端口上")
            return
        if not dp.get("multi") and any(e.dst == target.node.id and e.dst_port == dp["id"] and e.id != hold for e in self.edges):
            self._explain("这个输入已经有连线。原来的连线保留。" if hold else "这个输入已经有连线。从圆点或线头再拖一次，可以改接到别的端口。")
            return
        self._push_undo()
        if hold:
            self.detach_edge(hold)
        kind = "layer" if sp["type"] == "layer" else "data"
        self.add_edge(wire["src"], target.node.id, sp["id"], dp["id"], kind)
        self.touch()
        self.st_run.setText(f"已连接 {_cn(src_node.module)} → {_cn(target.node.module)}")

    def _explain(self, text: str):
        self.st_run.setText(text)
        from PyQt5.QtWidgets import QToolTip
        from PyQt5.QtGui import QCursor
        QToolTip.showText(QCursor.pos(), text)

    def select_node(self, nid: str, additive: bool):
        if not additive:
            self.sel_nodes = {nid}
        else:
            if nid in self.sel_nodes:
                self.sel_nodes.discard(nid)
            else:
                self.sel_nodes.add(nid)
        self.sel_edge = ""
        self._paint_sel()
        node = self._node(nid) if nid in self.sel_nodes else None
        if node:
            self._build_form(node)
        elif not self.sel_nodes:
            self._show_empty()

    def select_many(self, ids: list[str]):
        self.sel_nodes = set(ids)
        self.sel_edge = ""
        self._paint_sel()
        if len(ids) == 1:
            self._build_form(self._node(ids[0]))

    def select_edge(self, eid: str):
        self.sel_nodes = set()
        self.sel_edge = eid
        self._paint_sel()

    def clear_selection(self):
        self.sel_nodes = set()
        self.sel_edge = ""
        self._paint_sel()
        self._show_empty()

    def _paint_sel(self):
        for nid, item in self.node_items.items():
            item.picked = nid in self.sel_nodes
            item.update()
        for eid, item in self.edge_items.items():
            item.picked = eid == self.sel_edge
            item.update()
        self.canvas.mini.update()

    def _node(self, nid: str) -> FlowNode | None:
        for n in self.nodes:
            if n.id == nid:
                return n
        return None

    def _show_empty(self):
        self.param_search.clear()
        self._clear_layout(self.common_layout)
        lab = QLabel("在画布上点一个节点，这里改它的参数。浏览左侧模块不会改掉当前节点。")
        lab.setWordWrap(True)
        lab.setObjectName("hint")
        self.common_layout.addWidget(lab)
        self.common_layout.addStretch(1)
        self.param_title.setText("节点参数")

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def _build_form(self, node: FlowNode):
        self._building = True
        self.param_search.clear()
        self._clear_layout(self.common_layout)
        self._clear_layout(self.adv_layout)
        self.param_icon.setPixmap(gmt_icons.icon(gmt_icons.module_kind(node.module), 16, "#1f4e89").pixmap(16, 16))
        self.param_title.setText(f"{_cn(node.module)}   {node.module}")
        fav = node.module in (self.prefs.get("favorites") or [])
        self.star_btn.setText("★" if fav else "☆")
        if node.missing:
            lab = QLabel("当前 GMT 目录里没有这个模块，节点和参数都保留着。")
            lab.setWordWrap(True)
            self.common_layout.addWidget(lab)
        self._proj_warn = ("", None)
        self._form_inputs(node)
        self._form_friendly(node)
        if node.module in SUBCMD or (node.module == "mlconverter" and node.fields.get("subcmd")):
            self._form_sub(node)
        self.common_layout.addStretch(1)
        self.adv_layout.addStretch(1)
        for layout in (self.common_layout, self.adv_layout):
            host = layout.parentWidget()
            for w in host.findChildren(QWidget) if host else []:
                if not w.property("help_module"):
                    self._arm(w, node.module, None, deep=False)
        self._refresh_cmd(node)
        self._building = False
        item = self.node_items.get(node.id)
        if item:
            item.refresh()

    def _section(self, text: str) -> QLabel:
        lab = QLabel(text)
        lab.setObjectName("section")
        return lab

    def _form_inputs(self, node: FlowNode):
        self.common_layout.addWidget(self._section("输入数据"))
        ports = gmt_modules_ext.module_ports(_mod(node.module))["in"]
        file_ports = [p for p in ports if p["type"] != "layer"]
        if not file_ports:
            self.common_layout.addWidget(QLabel("此节点无需连接输入文件。"))
        for port in file_ports:
            if port["type"] == "cpt":
                continue
            link = next((e for e in self.edges if e.dst == node.id and e.dst_port == port["id"]), None)
            src_key, path_key = _input_keys(port)
            pid = port.get("id") or ""
            help_key = f"port:{pid}" if gmt_semantics.positional_help(node.module, pid) else path_key
            title = QLabel(port["label"])
            title.setObjectName("fieldLabel")
            self._arm(title, node.module, None, help_key)
            self.common_layout.addWidget(title)
            if link:
                src = self._node(link.src)
                lab = QLabel(("✓  " if src else "") + (f"{_cn(src.module)}" if src else "上游"))
                self._arm(lab, node.module, None, help_key)
                self.common_layout.addWidget(lab)
                if src_key:
                    combo = QComboBox()
                    combo.addItem("用上游连线", "link")
                    combo.addItem("用下面的文件", "file")
                    combo.setCurrentIndex(0 if node.fields.get(src_key) != "file" else 1)
                    combo.currentIndexChanged.connect(lambda _i, n=node, k=src_key, c=combo: self._set(n, k, c.currentData() or ""))
                    self._arm(combo, node.module, None, help_key)
                    self.common_layout.addWidget(combo)
                    if node.fields.get(src_key) == "file":
                        self._file_edit(node, path_key, port["label"], help_key)
            else:
                self._file_edit(node, path_key, port["label"], help_key)

    def _file_edit(self, node: FlowNode, key: str, label: str, help_key: str | None = None):
        row = QHBoxLayout()
        edit = QLineEdit(node.fields.get(key) or "")
        self._arm(edit, node.module, None, help_key or key)
        edit.setPlaceholderText(label)
        edit.editingFinished.connect(lambda n=node, k=key, e=edit: self._set_file(n, k, e.text()))
        browse = QPushButton("浏览")
        browse.setObjectName("tool")
        def pick(n=node, k=key, e=edit):
            path, _ = QFileDialog.getOpenFileName(self, label, str(_root()))
            if path:
                e.setText(path)
                self._set_file(n, k, path)
        browse.clicked.connect(pick)
        self._arm(browse, node.module, None, help_key or key)
        row.addWidget(edit, 1)
        row.addWidget(browse)
        self.common_layout.addLayout(row)

    def _set_file(self, node: FlowNode, key: str, value: str):
        self._set(node, key, value.strip())
        if key == "infile_path":
            self._set(node, "src_grid", "file")
        elif key == "intensity_path":
            self._set(node, "src_intensity", "file")
            self._set(node, "hillshade", "1")
        elif key == "comp2_path":
            self._set(node, "src_comp2", "file")
        elif key == "table_path":
            self._set(node, "src_table", "file")
        elif key == "opt_C":
            self._set(node, "src_cpt", "file")
            self._set(node, "opt_C_on", "1")

    def _section_row(self, text: str, kind: str) -> QWidget:
        row = QWidget()
        lay = QHBoxLayout(row)
        lay.setContentsMargins(0, 8, 0, 2)
        lay.setSpacing(6)
        icon = QLabel()
        icon.setPixmap(gmt_icons.icon(kind, 16, "#4b5563").pixmap(16, 16))
        lab = QLabel(text)
        lab.setObjectName("section")
        lay.addWidget(icon)
        lay.addWidget(lab)
        lay.addStretch(1)
        return row

    def _card(self) -> tuple[QWidget, QVBoxLayout]:
        card = QWidget()
        card.setObjectName("paramCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(6)
        return card, lay

    def _arm(self, widget: QWidget, module: str, flag: str | None, key: str | None = None, deep: bool = True):
        """右击控件本身和它内部的编辑框都直接打开这一项的说明，不弹二级菜单，也不改值。"""
        targets = [widget] + (widget.findChildren(QWidget) if deep else [])
        for target in targets:
            target.setContextMenuPolicy(Qt.CustomContextMenu)
            target.setProperty("help_module", module)
            target.setProperty("help_flag", flag or "")
            target.setProperty("help_key", key or "")
            try:
                target.customContextMenuRequested.disconnect()
            except TypeError:
                pass
            target.customContextMenuRequested.connect(lambda _p, m=module, f=flag, k=key: self.show_help(m, f, k))

    def _form_friendly(self, node: FlowNode):
        rows = gmt_semantics.views(node.module)
        if gmt_semantics.binds_region(node.module):
            self._region_card(node)
        if gmt_semantics.binds_projection(node.module):
            self._proj_card(node)
        if gmt_semantics.binds_cpt(node.module):
            self._cpt_card(node)
        if node.module in ("grdimage", "grdview"):
            shade = QCheckBox("使用连接的阴影网格")
            shade.setChecked(node.fields.get("hillshade")=="1" and node.fields.get("src_intensity")=="link")
            def use_link(on):
                self._push_undo()
                node.fields.update(hillshade="1" if on else "0",src_intensity="link",opt_I_on="0",opt_I="")
                self._refresh_cmd(node)
                self.touch()
                QTimer.singleShot(0,lambda: self._build_form(node) if self._primary() is node else None)
            shade.toggled.connect(use_link)
            self._arm(shade, node.module, "I", "hillshade")
            if any(e.dst==node.id and e.dst_port=="intensity" for e in self.edges):
                self.common_layout.addWidget(shade)
            self._shade = shade
        try:
            self._panel_values = gmt_modules_ext._assemble_friendly(node.module,node.fields)
        except ValueError:
            self._panel_values = dict(node.fields)
        consumed = gmt_semantics.consumed_flags(node.module)
        main, extra = [], []
        for row in rows:
            if row["flag"] in consumed or row["flag"] in SKIP_UI:
                continue
            if row["role"] == "cpt_common" or row["flag"] in set("bdefghioqswV"):
                extra.append(row)
            else:
                main.append(row)
        if node.module in ("meca","coupe"):
            order = "ASDTWLEGFIHNQBUXYcpt" if node.module=="coupe" else "SDTWLGEAFIHNBUXYcpt"
            main.sort(key=lambda row: order.find(row["flag"]) if row["flag"] in order else 99)
        if main:
            self.common_layout.addWidget(self._section_row("绘图与数据参数", gmt_icons.module_kind(node.module)))
            for row in main:
                self._semantic_row(node, row, self.common_layout)
        if extra:
            self.adv_layout.addWidget(self._section_row("公共选项", "table"))
            note = QLabel("右键查看填法、单位及使用限制。")
            note.setWordWrap(True)
            note.setObjectName("hint")
            self.adv_layout.addWidget(note)
            for row in extra:
                self._semantic_row(node, row, self.adv_layout)

    def _region_card(self, node: FlowNode):
        self.common_layout.addWidget(self._section_row("地图范围", "region"))
        card, lay = self._card()
        grid = QHBoxLayout()
        grid2 = QHBoxLayout()
        edits = {}
        for key, label, box in (("region_w", "西", grid), ("region_e", "东", grid), ("region_s", "南", grid2), ("region_n", "北", grid2)):
            lab = QLabel(label)
            lab.setObjectName("fieldLabel")
            edit = QLineEdit(str(node.fields.get(key) or ""))
            edit.setPlaceholderText(label)
            edit.editingFinished.connect(lambda n=node, k=key, e=edit: self._set(n, k, e.text().strip()))
            self._arm(lab, node.module, "R", key)
            self._arm(edit, node.module, "R", key)
            box.addWidget(lab)
            box.addWidget(edit)
            edits[key] = edit
        lay.addLayout(grid)
        lay.addLayout(grid2)
        read = QPushButton("从网格读取范围")
        read.setObjectName("tool")
        read.setIcon(gmt_icons.icon("grid", 16, "#1f4e89"))
        read.clicked.connect(lambda: self._read_region(node, edits))
        self._arm(read, node.module, "R")
        lay.addWidget(read)
        self.common_layout.addWidget(card)

    def _proj_card(self, node: FlowNode):
        purpose = "投影（坐标换算）" if node.module in ("mapproject", "grdproject") else "投影（地图显示）"
        self.common_layout.addWidget(self._section_row(purpose, "proj"))
        card, lay = self._card()
        combo = QComboBox()
        combo.addItem("不写入投影", "")
        for code, label in PROJS:
            combo.addItem(label, code)
        code = (node.fields.get("proj_code") or "").upper()
        idx = combo.findData(code)
        combo.setCurrentIndex(idx if idx >= 0 else 0)
        if idx <= 0 and node.fields.get("opt_J_on")!="0" and (node.fields.get("opt_J") or "").strip():
            combo.addItem("自定义  -J" + node.fields["opt_J"].strip(), "__raw__")
            combo.setCurrentIndex(combo.count()-1)
        combo.currentIndexChanged.connect(lambda _i, n=node, c=combo: self._set_proj_code(n, c.currentData() or ""))
        self._arm(combo, node.module, "J", "proj_code")
        lay.addWidget(combo)
        problems = []
        for key, label, unit, required in gmt_modules_ext.projection_fields(code):
            row = QHBoxLayout()
            lab = QLabel(label + ("" if required else "（可选）"))
            lab.setObjectName("fieldLabel")
            lab.setMinimumWidth(96)
            edit = QLineEdit(str(node.fields.get(key) or ""))
            edit.setPlaceholderText("必填" if required else "留空用 GMT 默认")
            edit.editingFinished.connect(lambda n=node, k=key, e=edit: self._set(n, k, e.text().strip()))
            self._arm(lab, node.module, "J", key)
            self._arm(edit, node.module, "J", key)
            row.addWidget(lab)
            row.addWidget(edit, 1)
            if unit:
                u = QLabel(unit)
                self._arm(u, node.module, "J", key)
                row.addWidget(u)
            lay.addLayout(row)
        if code:
            mode = QComboBox()
            mode.addItem("按图宽", "width")
            mode.addItem("按比例尺", "scale")
            mode.setCurrentIndex(1 if node.fields.get("proj_size_mode") == "scale" else 0)
            mode.currentIndexChanged.connect(lambda _i, n=node, m=mode: self._set_proj_code(n, n.fields.get("proj_code") or "", size_mode=m.currentData()))
            self._arm(mode, node.module, "J", "proj_size_mode")
            lay.addWidget(mode)
        row = QHBoxLayout()
        if node.fields.get("proj_size_mode") == "scale" and code:
            lab = QLabel("比例尺")
            lab.setObjectName("fieldLabel")
            scale = QLineEdit(str(node.fields.get("proj_scale") or ""))
            scale.setPlaceholderText("1:5000000")
            scale.editingFinished.connect(lambda n=node, e=scale: self._set(n, "proj_scale", e.text().strip()))
            self._arm(lab, node.module, "J", "proj_scale")
            self._arm(scale, node.module, "J", "proj_scale")
            row.addWidget(lab)
            row.addWidget(scale, 1)
        else:
            lab = QLabel("图宽")
            lab.setObjectName("fieldLabel")
            self._arm(lab, node.module, "J", "width_cm")
            row.addWidget(lab)
            width = QDoubleSpinBox()
            width.setDecimals(3)
            width.setRange(0.001, 100000)
            width.setSingleStep(0.5)
            try:
                width.setValue(float(node.fields.get("width_cm") or 12))
            except ValueError:
                width.setValue(12)
            width.valueChanged.connect(lambda v, n=node: self._set(n, "width_cm", _num_text(v)))
            unit = QComboBox()
            unit.addItem("cm", "c")
            unit.addItem("inch", "i")
            unit.addItem("pt", "p")
            unit.setCurrentIndex(max(0,unit.findData(node.fields.get("width_unit") or "c")))
            unit.currentIndexChanged.connect(lambda _i, n=node, u=unit: self._set(n, "width_unit", u.currentData()))
            self._arm(width, node.module, "J", "width_cm")
            self._arm(unit, node.module, "J", "width_unit")
            row.addWidget(width)
            row.addWidget(unit)
        lay.addLayout(row)
        warn = QLabel()
        warn.setWordWrap(True)
        warn.setStyleSheet("color:#c42b1c;")
        self._arm(warn, node.module, "J", "proj_code")
        lay.addWidget(warn)
        self._proj_warn = (node.id, warn)
        self._refresh_proj_warning(node)
        self.common_layout.addWidget(card)

    def _refresh_proj_warning(self, node: FlowNode):
        nid, warn = getattr(self, "_proj_warn", ("", None))
        if warn is None or nid != node.id:
            return
        try:
            problems = gmt_modules_ext.projection_arg(node.fields)[1] if node.fields.get("proj_code") else []
            warn.setText("还不能出图：" + "；".join(problems) if problems else "")
            warn.setVisible(bool(problems))
        except RuntimeError:
            self._proj_warn = ("", None)

    def _set_proj_code(self, node: FlowNode, code: str, size_mode: str | None = None):
        if self._building:
            return
        self._push_undo()
        node.fields["opt_J_on"]="1" if code else "0"
        node.fields["proj_code"] = code
        if size_mode:
            node.fields["proj_size_mode"] = size_mode
        if not code:
            node.fields["opt_J"] = ""
            node.fields["opt_J_on"] = "0"
        if not (node.fields.get("width_cm") or "").strip():
            node.fields["width_cm"] = "12"
        gmt_modules_ext.sync_friendly(node.module, node.fields)
        self._refresh_cmd(node)
        item = self.node_items.get(node.id)
        if item:
            item.refresh()
        self.touch()
        QTimer.singleShot(0, lambda n=node: self._build_form(n) if self._primary() is n else None)

    def _match_event_depths(self, node, source, label):
        try:
            low,high = gmt_modules_ext.depth_range(node.fields)
        except (ValueError,OSError) as exc:
            label.setText(str(exc))
            return
        self._push_undo()
        value = f"{low:.12g}/{high:.12g}/9+n"
        source.fields.pop("cpt_range",None)
        source.fields.update(opt_T=value,opt_T_on="1")
        label.setText(f"已将上游色带设为 {low:g} 至 {high:g}，共 8 档。更改目录或深度筛选后请重新匹配。")
        if source.id in self.node_items:
            self.node_items[source.id].refresh()
        self._refresh_cmd(node)
        self.touch()

    def _cpt_card(self, node: FlowNode):
        self.common_layout.addWidget(self._section_row("色标", "cpt"))
        card, lay = self._card()
        field = CptField(self, node)
        if node.module in ("meca", "coupe"):
            info = QLabel("按第 3 列深度着色，色带范围与深度单位应一致。")
            info.setWordWrap(True)
            self._arm(info, node.module, "C")
            lay.addWidget(info)
            if node.module == "meca":
                info.setText("按第 3 列深度着色。GMT 会按有效深度范围重采样，请同步色标上下界。")
                src = next((self._node(e.src) for e in self.edges if e.dst == node.id and e.dst_port=="cpt"),None)
                if src and src.module=="makecpt":
                    match = QPushButton("按事件深度更新上游色带 · 8 档")
                    match.setObjectName("pick")
                    match.clicked.connect(lambda: self._match_event_depths(node,src,info))
                    self._arm(match,node.module,"C")
                    lay.addWidget(match)
        self._arm(field, node.module, "C", None if node.module in ("meca","coupe") else "cpt_name")
        lay.addWidget(field)
        self.common_layout.addWidget(card)

    def _filter_params(self, text):
        """按区分大小写的 GMT 标志或中文定位，包括组合控件。"""
        query = text.strip()
        if not query:
            self.param_tabs.widget(0).verticalScrollBar().setValue(0)
            self.param_search.setStyleSheet("")
            return
        found = []
        for tab, sheet in enumerate((self.common, self.advanced)):
            for child in sheet.findChildren(QWidget):
                flag = child.property("help_flag") or ""
                if query.startswith("-"):
                    match = query == "-" + flag
                else:
                    match = query in (child.property("terms") or "")
                    if isinstance(child, QLabel):
                        match |= query in child.text()
                if match:
                    found.append((tab,child))
        self.param_search.setStyleSheet("" if found else "color: #aa341e")
        if found:
            index, target = found[0]
            self.param_tabs.setCurrentIndex(index)
            sc = self.param_tabs.widget(index)
            sc.verticalScrollBar().setValue(target.mapTo(sc.widget(), QPoint(0,0)).y()-6)

    def _semantic_row(self, node: FlowNode, row: dict, layout):
        flag = row["flag"]
        info = gmt_semantics.param_help(node.module,flag) or {}
        card = QFrame()
        card.setObjectName("option")
        card.setProperty("terms", info.get("title","")+row["zh"])
        lay = QVBoxLayout(card)
        lay.setContentsMargins(11,9,11,10)
        lay.setSpacing(6)
        top = QHBoxLayout()
        badge = QLabel("-"+flag)
        badge.setObjectName("flag")
        top.addWidget(badge)
        title = QLabel(info.get("title") or row["zh"].split("。")[0])
        title.setTextFormat(Qt.PlainText)
        title.setObjectName("optionTitle")
        title.setWordWrap(True)
        top.addWidget(title,1)
        detail = QPushButton("说明")
        detail.setObjectName("guide")
        detail.setToolTip("使用说明与示例 · 右键或 F1")
        detail.clicked.connect(lambda: self.show_help(node.module,flag))
        top.addWidget(detail)
        lay.addLayout(top)
        summary = info.get("summary") or row["zh"]
        if summary.rstrip("。") != title.text().rstrip("。"):
            desc = QLabel(summary)
            desc.setTextFormat(Qt.PlainText)
            desc.setWordWrap(True)
            desc.setObjectName("detail")
            lay.addWidget(desc)
        layout.addWidget(card)
        fields = self._panel_values
        val = fields.get("opt_"+flag) or ""
        active = str(fields.get("opt_"+flag+"_on") or ("1" if val else "0")).lower() in ("1","true","yes","on")
        if (info.get("toggle") or row["role"]=="switch" or row["type"]=="checkbox") and not val:
            box = QCheckBox("启用 "+title.text() if len(title.text())<14 else "启用 -"+flag)
            box.setChecked(active)
            box.toggled.connect(lambda on: self._set_opt(node,flag,"1" if on else "0",""))
            lay.addWidget(box)
            self._arm(card,node.module,flag)
            return
        line = QHBoxLayout()
        edit = QLineEdit(val if active else "")
        edit.setObjectName("optValue")
        edit.setAccessibleName(title.text()+" -"+flag)
        syntax = info.get("syntax","")[len(flag)+1:].strip()
        hint = info.get("hint") or (syntax if syntax.startswith(("<","[","+")) and len(syntax)<32 else "")
        edit.setPlaceholderText(hint or ("输入必需参数值" if info.get("required") else "自定义值"))
        line.addWidget(edit,1)
        off = QPushButton("清除")
        off.setObjectName("guide")
        line.addWidget(off)
        lay.addLayout(line)
        buttons = []
        picks = info.get("picks",[])
        if picks:
            bar = QHBoxLayout()
            bar.setSpacing(5)
            for label, value in picks:
                btn = QPushButton(label)
                btn.setObjectName("pick")
                btn.setCheckable(True)
                btn.setToolTip(f"填入 -{flag}{value}")
                btn.clicked.connect(lambda _, v=value: commit(v,True))
                bar.addWidget(btn)
                buttons.append((btn,value))
            bar.addStretch(1)
            lay.addLayout(bar)
        warning = QLabel()
        warning.setWordWrap(True)
        warning.setObjectName("invalid")
        lay.addWidget(warning)

        def render(value, on):
            off.setVisible(on)
            edit.setPlaceholderText(("已启用  -"+flag) if on and not value else hint or "自定义值")
            for button,raw in buttons:
                button.setChecked(on and raw==value)
            message = param_guide.problem(info,value) if on else ""
            warning.setText(message)
            warning.setVisible(bool(message))

        def commit(value,on):
            value = value.strip()
            edit.setText(value)
            edit.setModified(False)
            render(value,on)
            self._set_opt(node,flag,"1" if on else "0",value)

        off.clicked.connect(lambda: commit("",False))
        edit.textEdited.connect(lambda text: render(text.strip(),bool(text.strip())))
        edit.editingFinished.connect(lambda: commit(edit.text(),bool(edit.text().strip())) if edit.isModified() else None)
        render(val,active)
        self._arm(card,node.module,flag)

    def _set_opt(self, node: FlowNode, flag: str, on: str, value: str):
        if self._building:
            return
        self._push_undo()
        if node.module == "makecpt" and flag == "T":
            node.fields.pop("cpt_range", None)
        if flag=="W" and node.module=="coast":
            node.fields.pop("pen_w",None)
        if flag=="D" and node.module=="colorbar":
            node.fields.pop("bar_pos",None)
        if node.module=="grdgradient" and flag in ("A","N") and node.fields.get("azimuth"):
            # Transfer both derived options before retiring the legacy shortcut.
            assembled = gmt_modules_ext._assemble_friendly(node.module,node.fields)
            for k in ("opt_A","opt_A_on","opt_N","opt_N_on"):
                if k in assembled:
                    node.fields[k] = assembled[k]
            node.fields.pop("azimuth",None)
        if node.module in ("grdimage","grdview") and flag=="I":
            node.fields.update(hillshade=on,src_intensity="manual")
            self._shade.blockSignals(True)
            self._shade.setChecked(False)
            self._shade.blockSignals(False)
        if flag=="B" and node.module in ("grdimage","grdview","colorbar"):

            node.fields["show_frame"] = on
        node.fields[f"opt_{flag}_on"] = on
        node.fields[f"opt_{flag}"] = value
        rebuild = False
        if flag == "R" and gmt_semantics.binds_region(node.module):
            parsed = gmt_modules_ext.parse_region(value) if value else None
            for key in gmt_modules_ext.REGION_KEYS:
                node.fields[key] = parsed[key] if parsed else ""
            rebuild = True
        if flag == "J" and gmt_semantics.binds_projection(node.module):
            parsed = gmt_modules_ext.parse_projection(value) if value else None
            if parsed:
                node.fields.update(parsed)
            else:
                node.fields["proj_code"] = ""
            rebuild = True
        self._refresh_cmd(node)
        if rebuild:
            QTimer.singleShot(0, lambda n=node: self._build_form(n) if self._primary() is n else None)
        item = self.node_items.get(node.id)
        if item:
            item.refresh()
        self.touch()

    def _form_sub(self, node: FlowNode):
        title = "转换参数" if node.module == "mlconverter" else "子命令 / 位置参数"
        self.common_layout.addWidget(self._section_row(title, "misc"))
        if node.module == "mlconverter":
            note = QLabel("旧工程附加选项。改用单独的开关前请删除重复项。")
            note.setWordWrap(True)
            self.common_layout.addWidget(note)
        edit = QLineEdit(node.fields.get("subcmd") or "")
        edit.setPlaceholderText(SUBCMD.get(node.module, "位置参数"))
        edit.editingFinished.connect(lambda n=node, e=edit: self._set(n, "subcmd", e.text().strip()))
        self._arm(edit, node.module, None, "subcmd")
        self.common_layout.addWidget(edit)

    def _set_cpt(self, node: FlowNode, name: str):
        if not gmt_semantics.binds_cpt(node.module):
            return
        self._push_undo()
        touched = []

        def write(target: FlowNode, key: str, value: str):
            target.fields[key] = value
            if target not in touched:
                touched.append(target)

        link = next((e for e in self.edges if e.dst == node.id and e.dst_port == "cpt"), None)
        src = self._node(link.src) if link else None
        if src is not None and gmt_semantics.binds_cpt(src.module):
            write(src, "cpt_name", name)
            write(src, "opt_C", name)
            write(src, "opt_C_on", "1" if name else "0")
            for edge in self.edges:
                if edge.src == src.id and edge.src_port == "cpt":
                    dst = self._node(edge.dst)
                    if dst is not None:
                        write(dst, "cpt_name", name)
                        write(dst, "src_cpt", "link")
        else:
            write(node, "cpt_name", name)
            if node.fields.get("src_cpt") != "link":
                write(node, "opt_C", name)
                write(node, "opt_C_on", "1" if name else "0")
        for target in touched:
            item = self.node_items.get(target.id)
            if item:
                item.refresh()
        self._refresh_cmd(node if node in touched else (src or node))
        self.touch()

    def _read_region(self, node: FlowNode, edits: dict):
        path = (node.fields.get("infile_path") or "").strip()
        if not path or not Path(path).is_file():
            link = next((e for e in self.edges if e.dst == node.id and e.dst_port == "grid"), None)
            src = self._node(link.src) if link else None
            if src and all(src.fields.get(k) for k in ("region_w", "region_e", "region_s", "region_n")):
                for k in ("region_w", "region_e", "region_s", "region_n"):
                    edits[k].setText(str(src.fields[k]))
                    self._set(node, k, str(src.fields[k]))
                return
            self.st_run.setText("还没有可读的网格文件")
            return
        region = gmt_modules_ext._grid_region(_ctx(), path)
        parts = region.split("/") if region else []
        if len(parts) != 4:
            self.st_run.setText("没有从网格里读到范围")
            return
        keys = ("region_w", "region_e", "region_s", "region_n")
        for k, v in zip(keys, parts):
            edits[k].setText(_num_text(v))
            self._set(node, k, _num_text(v))
    def _set(self, node: FlowNode, key: str, value: str):
        if self._building:
            return
        if node.fields.get(key) == value:
            return
        self._push_undo()
        node.fields[key] = value
        if key in gmt_modules_ext.REGION_KEYS:
            node.fields["opt_R"] = gmt_modules_ext.compose_region(node.fields)
            node.fields["opt_R_on"] = "1" if node.fields["opt_R"] else "0"
        if key in gmt_modules_ext.REGION_KEYS or key.startswith("proj_") or key in ("width_cm", "width_unit"):
            gmt_modules_ext.sync_friendly(node.module, node.fields)
            if key.startswith("proj_") or key == "width_cm":
                QTimer.singleShot(0, lambda n=node: self._refresh_proj_warning(n))
        self._refresh_cmd(node)
        item = self.node_items.get(node.id)
        if item:
            item.refresh()
        self.touch()

    def _refresh_cmd(self, node: FlowNode):
        mod = _mod(node.module)
        if not mod:
            self.command.setPlainText("目录里没有这个模块。")
            return
        try:
            fields = gmt_modules_ext._assemble_friendly(node.module, node.fields)
        except ValueError as error:
            self.command.setPlainText(str(error))
            return
        if fields.get("src_grid") == "link" and not (fields.get("infile_path") or "").strip():
            fields["infile_path"] = "上游网格"
        try:
            args, _ = gmt_modules_ext.build_module_command(mod, fields, {}, server.UPLOADS, "preview")
            self.command.setPlainText("gmt " + node.module + " " + " ".join(args))
        except Exception as exc:
            self.command.setPlainText(str(exc))

    def _toggle_fav(self):
        node = self._primary()
        if not node:
            return
        fav = list(self.prefs.get("favorites") or [])
        if node.module in fav:
            fav = [n for n in fav if n != node.module]
        else:
            fav.insert(0, node.module)
        self.prefs["favorites"] = fav
        _save_prefs(self.prefs)
        self.star_btn.setText("★" if node.module in fav else "☆")
        self._fill_tree(self.search.text())

    def _primary(self) -> FlowNode | None:
        picked = None
        for n in self.nodes:
            if n.id in self.sel_nodes:
                picked = n
        return picked

    def _status_counts(self):
        self.st_nodes.setText(f"{len(self.nodes)} 个节点")

    def _cur_title(self) -> str:
        i = self._flow_index
        return self.flows[i]["title"] if 0 <= i < len(self.flows) else "未命名"

    def _set_title(self, text: str):
        i = self._flow_index
        if 0 <= i < len(self.flows):
            self.flows[i]["title"] = text or "未命名"
            self._refresh_tab(i)

    def _refresh_tab(self, i: int):
        if not (0 <= i < len(self.flows) and i < self.flow_tabs.count()):
            return
        f = self.flows[i]
        dirty = self._dirty if i == self._flow_index else f.get("dirty")
        self.flow_tabs.setTabText(i, f["title"] + (" *" if dirty else ""))
        self.flow_tabs.setTabToolTip(i, f.get("path") or "尚未保存成文件")

    def _set_dirty(self, value: bool):
        self._dirty = bool(value)
        if 0 <= self._flow_index < len(self.flows):
            self.flows[self._flow_index]["dirty"] = self._dirty
        self._refresh_tab(self._flow_index)

    def snapshot(self) -> dict:
        title = self._cur_title()
        return {
            "version": 2,
            "name": title,
            "dpi": self.dpi_value,
            "nodes": [
                {"id": n.id, "module": n.module, "x": n.x, "y": n.y, "seq": n.seq, "fields": n.fields}
                for n in self.nodes
            ],
            "edges": [
                {"id": e.id, "from": e.src, "to": e.dst, "from_port": e.src_port, "to_port": e.dst_port, "kind": e.kind}
                for e in self.edges
            ],
        }

    def _push_undo(self):
        if self._loading:
            return
        snap = json.dumps(self.snapshot(), ensure_ascii=False, sort_keys=True)
        if self._undo and self._undo[-1] == snap:
            return
        self._undo.append(snap)
        if len(self._undo) > 40:
            self._undo.pop(0)
        self._redo.clear()

    def undo(self):
        if not self._undo:
            return
        self._redo.append(json.dumps(self.snapshot(), ensure_ascii=False, sort_keys=True))
        self.load_snap(json.loads(self._undo.pop()), persist=True)

    def redo(self):
        if not self._redo:
            return
        self._undo.append(json.dumps(self.snapshot(), ensure_ascii=False, sort_keys=True))
        self.load_snap(json.loads(self._redo.pop()), persist=True)

    def touch(self, dirty: bool = True):
        if self._loading:
            return
        if dirty:
            self._set_dirty(True)
        self._status_counts()
        if not self._allow_persist:
            return
        try:
            (_root() / "last_flow.json").write_text(json.dumps(self.snapshot(), ensure_ascii=False, indent=2), encoding="utf-8")
            self._write_session()
        except Exception:
            pass

    def _session_data(self) -> dict:
        self._stash(self._flow_index)
        return {
            "version": 1,
            "active": self._flow_index,
            "flows": [
                {"title": f["title"], "snap": f["snap"], "path": f.get("path") or "", "dirty": bool(f.get("dirty"))}
                for f in self.flows
            ],
        }

    def _write_session(self):
        data = json.dumps(self._session_data(), ensure_ascii=False, indent=1)
        target = _root() / "last_session.json"
        tmp = target.with_suffix(".tmp")
        tmp.write_text(data, encoding="utf-8")
        os.replace(tmp, target)

    def _restore_session(self, path: Path | None = None) -> bool:
        path = path or _root() / "last_session.json"
        if not path.is_file():
            return False
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            items = [f for f in data.get("flows") or [] if isinstance(f.get("snap"), dict)]
        except Exception:
            return False
        if not items:
            return False
        self._flow_guard = True
        while self.flow_tabs.count():
            self.flow_tabs.removeTab(0)
        self.flows = []
        for raw in items:
            f = _blank_flow(raw.get("title") or "未命名", raw["snap"])
            f["path"] = raw.get("path") or ""
            f["dirty"] = bool(raw.get("dirty"))
            self.flows.append(f)
            self.flow_tabs.addTab(QWidget(), f["title"])
        active = int(data.get("active") or 0)
        active = active if 0 <= active < len(self.flows) else 0
        self.flow_tabs.setCurrentIndex(active)
        self._flow_guard = False
        self._flow_index = -1
        self._activate(active)
        for i in range(len(self.flows)):
            self._refresh_tab(i)
        return True

    def _reset_scene(self):
        for item in list(self.node_items.values()) + list(self.edge_items.values()):
            self.canvas.scene().removeItem(item)
        self.nodes.clear()
        self.edges.clear()
        self.node_items.clear()
        self.edge_items.clear()
        self.sel_nodes = set()
        self.sel_edge = ""

    def load_snap(self, snap: dict, persist: bool = False):
        migrated, warnings = gmt_modules_ext.migrate_workflow(snap or {}, _catalog(), _root())
        self._loading = True
        try:
            self._reset_scene()
            self._set_title(migrated.get("name") or "未命名")
            try:
                self.dpi_value = int(migrated.get("dpi") or 160)
            except (TypeError, ValueError):
                self.dpi_value = 160
            for raw in migrated.get("nodes") or []:
                self.add_node(ALIASES.get(raw["module"], raw["module"]), raw.get("x", 40), raw.get("y", 40), raw.get("fields") or {}, raw.get("id"), raw.get("seq"))
            for raw in migrated.get("edges") or []:
                if raw.get("from_port") and raw.get("to_port"):
                    self.add_edge(raw["from"], raw["to"], raw["from_port"], raw["to_port"], raw.get("kind") or "data", raw.get("id"))
            if self.nodes:
                self.select_node(self.nodes[0].id, False)
            else:
                self._show_empty()
        finally:
            self._loading = False
        if warnings:
            self.log.appendPlainText("\n".join(warnings))
        if persist:
            self.touch()
        self._status_counts()
        QTimer.singleShot(0, self.fit)

    def _confirm(self) -> bool:
        if not self.nodes or not self._allow_persist:
            return True
        return QMessageBox.question(self, "GMT 绘图", "用这个例子换掉当前工作流？") == QMessageBox.Yes

    def new_flow(self):
        if self.nodes and not self._confirm():
            return
        self._push_undo()
        self._reset_scene()
        self._set_title("未命名")
        self._show_empty()
        self.touch()

    def _place(self, name, x, y, fields) -> FlowNode:
        return self.add_node(name, x, y, fields)

    def load_terrain(self, confirm=True):
        if confirm and not self._confirm():
            return
        grid, (w, e, s, n) = _wide_grid()
        self._loading = True
        self._reset_scene()
        self._set_title("西太平洋地形")
        a = self._place("grdcut", 40, 40, {"infile_path": grid, "region_w": w, "region_e": e, "region_s": s, "region_n": n, "src_grid": "file"})
        b = self._place("makecpt", 40, 200, {"cpt_name": "geo", "cpt_range": "-10000/2000"})
        c = self._place("grdgradient", 40, 360, {"azimuth": "315", "src_grid": "link"})
        d = self._place("grdimage", 300, 160, {
            "src_grid": "link", "src_cpt": "link", "src_intensity": "link", "hillshade": "1", "show_frame": "1",
            "proj_code": "M", "width_cm": "15", "width_unit": "c", "cpt_name": "geo",
            "region_w": w, "region_e": e, "region_s": s, "region_n": n,
        })
        e1 = self._place("coast", 560, 70, {"pen_w": "0.5"})
        f = self._place("colorbar", 560, 250, {"bar_pos": "bottom", "show_frame": "1", "width_cm": "15"})
        self.add_edge(a.id, d.id, "grid", "grid", "data")
        self.add_edge(a.id, c.id, "grid", "grid", "data")
        self.add_edge(b.id, d.id, "cpt", "cpt", "data")
        self.add_edge(c.id, d.id, "intensity", "intensity", "data")
        self.add_edge(d.id, e1.id, "layer", "layer", "layer")
        self.add_edge(e1.id, f.id, "layer", "layer", "layer")
        self._loading = False
        self.select_node(d.id, False)
        self.touch()
        QTimer.singleShot(0, self.fit)

    def load_cut(self, confirm=True):
        if confirm and not self._confirm():
            return
        grid = _sample_grid()
        self._loading = True
        self._reset_scene()
        self._set_title("裁剪后成像")
        a = self._place("grdcut", 40, 80, {"infile_path": grid, "region_w": "148", "region_e": "162", "region_s": "14", "region_n": "26", "src_grid": "file"})
        b = self._place("grdimage", 300, 80, {
            "src_grid": "link", "hillshade": "0", "show_frame": "1", "proj_code": "M", "width_cm": "12",
            "width_unit": "c", "cpt_name": "geo", "region_w": "148", "region_e": "162", "region_s": "14", "region_n": "26",
        })
        c = self._place("coast", 560, 40, {"pen_w": "0.55"})
        d = self._place("colorbar", 560, 200, {"bar_pos": "bottom", "show_frame": "1"})
        self.add_edge(a.id, b.id, "grid", "grid", "data")
        self.add_edge(b.id, c.id, "layer", "layer", "layer")
        self.add_edge(c.id, d.id, "layer", "layer", "layer")
        self._loading = False
        self.select_node(b.id, False)
        self.touch()
        QTimer.singleShot(0, self.fit)

    def chain(self):
        figs = [n for n in self.nodes if (_mod(n.module) or {}).get("is_plotting") or n.module in ("figure", "inset", "subplot")]
        figs.sort(key=lambda n: n.seq)
        self._push_undo()
        for i in range(len(figs) - 1):
            outs = gmt_modules_ext.module_ports(_mod(figs[i].module))["out"]
            ins = gmt_modules_ext.module_ports(_mod(figs[i + 1].module))["in"]
            op = next((p for p in outs if p["type"] == "layer"), None)
            ip = next((p for p in ins if p["type"] == "layer"), None)
            if op and ip:
                self.add_edge(figs[i].id, figs[i + 1].id, op["id"], ip["id"], "layer")
        self.touch()
        self.st_run.setText("已按添加顺序串成图层")

    def auto_layout(self):
        if not self.nodes:
            return
        self._push_undo()
        indeg = {n.id: 0 for n in self.nodes}
        outs = {n.id: [] for n in self.nodes}
        for e in self.edges:
            outs[e.src].append(e.dst)
            indeg[e.dst] = indeg.get(e.dst, 0) + 1
        layer = {n.id: 0 for n in self.nodes}
        for _ in range(len(self.nodes) + 1):
            changed = False
            for e in self.edges:
                if layer[e.dst] < layer[e.src] + 1:
                    layer[e.dst] = layer[e.src] + 1
                    changed = True
            if not changed:
                break
        buckets: dict[int, list] = {}
        for n in sorted(self.nodes, key=lambda n: n.seq):
            buckets.setdefault(layer[n.id], []).append(n)
        for col, group in buckets.items():
            for row, n in enumerate(group):
                n.x = 40 + col * 250
                n.y = 40 + row * 140
                item = self.node_items.get(n.id)
                if item:
                    item.setPos(n.x, n.y)
        self.redraw_edges()
        self.touch()
        self.fit()

    def fit(self):
        if not self.node_items:
            return
        rect = None
        for item in self.node_items.values():
            r = item.sceneBoundingRect()
            rect = r if rect is None else rect.united(r)
        if rect:
            self.canvas.fitInView(rect.adjusted(-48, -48, 48, 48), Qt.KeepAspectRatio)
            if self.canvas.transform().m11() > 1.15:
                self.canvas.resetTransform()
                self.canvas.centerOn(rect.center())

    def zoom_by(self, factor: float):
        self.canvas.scale(factor, factor)

    def zoom_reset(self):
        self.canvas.resetTransform()

    def delete_selection(self):
        if not self.sel_nodes and not self.sel_edge:
            return
        self._push_undo()
        if self.sel_edge:
            item = self.edge_items.pop(self.sel_edge, None)
            if item:
                self.canvas.scene().removeItem(item)
            self.edges = [e for e in self.edges if e.id != self.sel_edge]
            self.sel_edge = ""
        ids = set(self.sel_nodes)
        self.edges = [e for e in self.edges if e.src not in ids and e.dst not in ids]
        for eid, item in list(self.edge_items.items()):
            if item.edge.src in ids or item.edge.dst in ids:
                self.canvas.scene().removeItem(item)
                del self.edge_items[eid]
        for nid in ids:
            item = self.node_items.pop(nid, None)
            if item:
                self.canvas.scene().removeItem(item)
        self.nodes = [n for n in self.nodes if n.id not in ids]
        self.sel_nodes = set()
        self._show_empty()
        self.touch()

    def copy_sel(self):
        ids = set(self.sel_nodes)
        self._clip = {
            "nodes": [n for n in self.snapshot()["nodes"] if n["id"] in ids],
            "edges": [e for e in self.snapshot()["edges"] if e["from"] in ids and e["to"] in ids],
        }

    def paste_sel(self):
        if not self._clip:
            return
        self._push_undo()
        mapping = {}
        for raw in self._clip["nodes"]:
            node = self.add_node(raw["module"], raw["x"] + 32, raw["y"] + 32, copy.deepcopy(raw.get("fields") or {}))
            mapping[raw["id"]] = node.id
        for raw in self._clip["edges"]:
            if raw["from"] in mapping and raw["to"] in mapping:
                self.add_edge(mapping[raw["from"]], mapping[raw["to"]], raw["from_port"], raw["to_port"], raw.get("kind") or "data")
        self.select_many(list(mapping.values()))
        self.touch()

    def _ancestors(self, nid: str) -> set[str]:
        want = {nid}
        changed = True
        while changed:
            changed = False
            for e in self.edges:
                if e.dst in want and e.src not in want:
                    want.add(e.src)
                    changed = True
        return want

    def run_to(self):
        node = self._primary()
        if not node:
            self.st_run.setText("先点选一个节点")
            return
        ids = self._ancestors(node.id)
        self._start(self._payload(ids))


    def open_script(self):
        self.script_win.refresh()
        self.script_win.show()
        self.script_win.raise_()
        self.script_win.activateWindow()

    def preview_figure(self):
        if not self.nodes:
            self.st_run.setText("画布是空的")
            return
        payload = self._payload(None)
        payload["dpi"] = 120
        payload["preview"] = True
        self.st_run.setText("全图预览：正在用 GMT 按 120 dpi 计算整张图")
        self._start(payload)

    def show_help(self, module: str, flag: str | None, key: str | None = None):
        self.help_win.show_text(help_text(module, flag, key))

    def help_under_cursor(self):
        from PyQt5.QtGui import QCursor
        found = []
        for w in (QApplication.widgetAt(QCursor.pos()), QApplication.focusWidget()):
            while w is not None and not w.property("help_module"):
                w = w.parentWidget()
            if w is not None:
                found.append(w)
        specific = [w for w in found if w.property("help_flag") or w.property("help_key")]
        if specific or found:
            w = (specific or found)[0]
            self.show_help(w.property("help_module"), w.property("help_flag") or None, w.property("help_key") or None)
            return
        node = self._primary()
        if node:
            self.show_help(node.module, None)
        else:
            self.show_manual("shortcuts")

    def show_port_help(self, module: str, hit: dict):
        side = "输出" if hit.get("side") == "out" else "输入"
        kind = TYPE_ZH.get(hit.get("type"), hit.get("type") or "")
        if side == "输入" and gmt_semantics.positional_help(module, hit.get("id") or ""):
            self.help_win.show_text(help_text(module, None, "port:" + hit["id"]) + (
                f"\n\n端口方向  输入；数据类型  {kind}\n只能接到同一种数据的端口，类型不对时线会变红并说明原因。"))
            return
        self.help_win.show_text(
            f"模块  {_cn(module)}  {module}\n"
            f"端口  {hit.get('label')}\n"
            f"方向  {side}\n"
            f"数据类型  {kind}\n"
            "只能接到同一种数据的端口。网格、色标、阴影、表格和图层不能混接。\n"
            "从输出圆点拖到输入圆点。靠近时会吸附。类型不对时线会变红，并说明原因。\n"
            "已经连上的线，拖线头或输入圆点可以断开并重新接。"
        )

    def _tree_menu(self, pos):
        item = self.tree.itemAt(pos)
        name = item.data(0, Qt.UserRole) if item else None
        if not name:
            return
        menu = QMenu(self)
        menu.addAction("模块说明", lambda n=name: self.show_help(n, None))
        menu.exec_(self.tree.viewport().mapToGlobal(pos))

    def run_flow(self):
        if not self.nodes:
            self.st_run.setText("画布是空的")
            return
        self._start(self._payload(None))

    def _payload(self, only: set[str] | None) -> dict:
        nodes = self.nodes if only is None else [n for n in self.nodes if n.id in only]
        edges = self.edges if only is None else [e for e in self.edges if e.src in only and e.dst in only]
        return {
            "version": 2,
            "name": self._cur_title() or "gmt_flow",
            "dpi": self.dpi_value,
            "nodes": [{"id": n.id, "module": n.module, "x": n.x, "y": n.y, "seq": n.seq, "fields": dict(n.fields)} for n in nodes],
            "edges": [{"id": e.id, "from": e.src, "to": e.dst, "from_port": e.src_port, "to_port": e.dst_port, "kind": e.kind} for e in edges],
        }

    def open_classic(self):
        dlg = ClassicDialog(self)
        if dlg.exec_() == QDialog.Accepted:
            fields = dlg.fields()
            self._classic_fields = fields
            self._start_kind("plot", fields)

    def _start(self, payload: dict):
        self._start_kind("flow", payload)

    def _start_kind(self, kind: str, payload: dict):
        if self._job and self._job.isRunning():
            self.st_run.setText("正在运行")
            return
        if not server.GMT:
            QMessageBox.warning(self, "GMT 绘图", "没有找到 GMT，不能出图。")
            return
        import threading
        self._cancel = threading.Event()
        server.CANCEL = self._cancel
        self.btn_run.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.st_run.setText("运行中")
        self._job_flow = self.flows[self._flow_index]["uid"] if 0 <= self._flow_index < len(self.flows) else ""
        for node in self.nodes:
            if kind == "flow":
                ids = {n["id"] for n in payload.get("nodes") or []}
                if node.id in ids:
                    node.status = "pending"
                    item = self.node_items.get(node.id)
                    if item:
                        item.update()
        self._job = JobThread(kind, payload, self._cancel)
        self._job.done.connect(self.on_job)
        self._job.start()

    def stop_job(self):
        if self._cancel:
            self._cancel.set()
        server.CANCEL.set()
        self.st_run.setText("正在停止")

    def on_job(self, res: dict):
        self.btn_run.setEnabled(True)
        self.btn_stop.setEnabled(False)
        ok = bool(res.get("ok"))
        status = res.get("node_status") or {}
        here = 0 <= self._flow_index < len(self.flows) and self.flows[self._flow_index]["uid"] == self._job_flow
        if not here:
            origin = next((f for f in self.flows if f["uid"] == self._job_flow), None)
            if origin is not None:
                origin["status"] = dict(origin.get("status") or {}, **status)
                origin["st_run"] = "运行完成" if ok else "失败"
            for fig in res.get("figures") or []:
                if not ok:
                    fig["error"] = res.get("error")
                self.viewer.add_figure(fig)
            return
        for node in self.nodes:
            if node.id in status:
                node.status = status[node.id]
            item = self.node_items.get(node.id)
            if item:
                item.update()
        text = res.get("log") or ""
        if res.get("error") and res["error"] not in text:
            text = str(res["error"]) + "\n" + text
        self.log.setPlainText(text or ("完成" if ok else "失败"))
        if not ok:
            self.log_panel.show()
        self.outputs.clear()
        figures = list(res.get("figures") or [])
        if res.get("_kind") == "plot" and res.get("paths"):
            job = res.get("job") or _uid("c")
            figures = [{
                "id": job + ":classic",
                "job_id": job,
                "name": (self._classic_fields or {}).get("title") or "经典成图",
                "dpi": int(float((self._classic_fields or {}).get("dpi") or 160)),
                "paths": res.get("paths") or {},
                "engine": "classic",
                "classic_fields": dict(self._classic_fields or {}),
                "snapshot": {"nodes": [], "name": "经典成图"},
            }]
        products = res.get("products") or {}
        for nid, path in products.items():
            if path:
                self.outputs.addItem(str(path))
        for fig in figures:
            for path in (fig.get("paths") or {}).values():
                self.outputs.addItem(str(path))
        n_ok = sum(1 for s in status.values() if s == "ok")
        elapsed = res.get("elapsed")
        if ok:
            self.st_run.setText(f"运行完成  {n_ok}/{len(status) or n_ok}" + (f"  耗时 {elapsed}s" if elapsed else ""))
        elif res.get("cancelled") or "已停止" in str(res.get("error")):
            self.st_run.setText("已停止")
        else:
            failed = [self._node(i).module for i, s in status.items() if s == "error" and self._node(i)]
            self.st_run.setText("失败：" + "、".join(failed) if failed else "失败")
        if figures:
            for fig in figures:
                if not ok:
                    fig["error"] = res.get("error")
                self.viewer.add_figure(fig)
        elif ok and products:
            self.log_panel.show()
            self.st_run.setText("数据处理完成")
        self._status_counts()

    def show_viewer(self):
        self.viewer.show()
        self.viewer.raise_()
        self.viewer.activateWindow()

    def _open_output(self, item):
        path = item.text()
        if Path(path).is_file():
            os.startfile(str(Path(path).parent))

    def _stash(self, i: int):
        """把画布上的当前页写回它自己的记录。只在离开、关闭、存会话时调用。"""
        if not (0 <= i < len(self.flows)):
            return
        f = self.flows[i]
        f["snap"] = self.snapshot()
        f["undo"], f["redo"] = self._undo, self._redo
        f["dirty"] = self._dirty
        f["status"] = {n.id: n.status for n in self.nodes if getattr(n, "status", "")}
        f["st_run"] = self.st_run.text()

    def _activate(self, i: int):
        f = self.flows[i]
        self._flow_index = i
        self._undo, self._redo = f["undo"], f["redo"]
        snap = f.get("snap") or {"version": 2, "name": f["title"], "dpi": self.dpi_value, "nodes": [], "edges": []}
        snap = dict(snap, name=f["title"])
        self.load_snap(snap, persist=False)
        for node in self.nodes:
            node.status = f.get("status", {}).get(node.id, node.status)
            item = self.node_items.get(node.id)
            if item:
                item.update()
        self.st_run.setText(f.get("st_run") or "就绪")
        self._dirty = bool(f.get("dirty"))
        self._refresh_tab(i)

    def _add_flow(self):
        self._stash(self._flow_index)
        self.flows.append(_blank_flow())
        self._flow_guard = True
        self.flow_tabs.addTab(QWidget(), "未命名")
        self.flow_tabs.setCurrentIndex(self.flow_tabs.count() - 1)
        self._flow_guard = False
        self._activate(len(self.flows) - 1)
        self.touch(dirty=False)

    def _flow_changed(self, index: int):
        if self._flow_guard or index < 0 or index == self._flow_index:
            return
        self._stash(self._flow_index)
        self._activate(index)

    def _ask_unsaved(self, title: str) -> str:
        if not self._allow_persist:
            return "discard"
        box = QMessageBox(self)
        box.setWindowTitle("GMT 绘图")
        box.setText(f"「{title}」有未保存的修改。")
        save = box.addButton("保存", QMessageBox.AcceptRole)
        drop = box.addButton("不保存", QMessageBox.DestructiveRole)
        box.addButton("取消", QMessageBox.RejectRole)
        box.exec_()
        if box.clickedButton() is save:
            return "save"
        if box.clickedButton() is drop:
            return "discard"
        return "cancel"

    def _close_flow(self, index: int):
        if not (0 <= index < len(self.flows)):
            return
        dirty = self._dirty if index == self._flow_index else self.flows[index].get("dirty")
        if dirty:
            answer = self._ask_unsaved(self.flows[index]["title"])
            if answer == "cancel":
                return
            if answer == "save":
                if index != self._flow_index:
                    self.flow_tabs.setCurrentIndex(index)
                if not self.save():
                    return
        if len(self.flows) <= 1:
            self.flows[0] = _blank_flow()
            self._flow_index = -1
            self._activate(0)
            self.touch(dirty=False)
            return
        current = self._flow_index
        self._flow_guard = True
        self.flow_tabs.removeTab(index)
        self.flows.pop(index)
        self._flow_guard = False
        if index == current:
            self._flow_index = -1
            self._activate(self.flow_tabs.currentIndex())
        else:
            self._flow_index = current - 1 if index < current else current
            if self.flow_tabs.currentIndex() != self._flow_index:
                self._flow_guard = True
                self.flow_tabs.setCurrentIndex(self._flow_index)
                self._flow_guard = False
        self.touch(dirty=False)

    def _rename_flow(self, index: int):
        from PyQt5.QtWidgets import QInputDialog
        if not (0 <= index < len(self.flows)):
            return
        text, ok = QInputDialog.getText(self, "流程名称", "名称", text=self.flows[index]["title"])
        if ok and text.strip():
            if index != self._flow_index:
                self.flow_tabs.setCurrentIndex(index)
            self._set_title(text.strip())
            self.touch()

    def _backup_if_ambiguous(self, path: Path, snap: dict) -> str:
        """旧工程里专用字段和高级值打架时，先把原文件复制一份再统一。"""
        _migrated, warnings = gmt_modules_ext.migrate_workflow(snap or {}, _catalog(), _root())
        notes = [w for w in warnings if w.startswith("歧义")]
        if not notes or not path.is_file():
            return ""
        import time
        backup_dir = _root() / "output" / "工程备份"
        backup_dir.mkdir(parents=True, exist_ok=True)
        target = backup_dir / f"{path.stem}_原始_{time.strftime('%Y%m%d_%H%M%S')}{path.suffix}"
        target.write_bytes(path.read_bytes())
        message = "\n".join(notes) + f"\n\n原文件已另存一份：{target}"
        self.log.appendPlainText(message)
        if self._allow_persist:
            QMessageBox.information(self, "GMT 绘图", message)
        return str(target)

    def save(self) -> bool:
        path = self.flows[self._flow_index].get("path") if 0 <= self._flow_index < len(self.flows) else ""
        if path:
            return self._save_to(path)
        return self.save_as()

    def save_as(self) -> bool:
        cur = self.flows[self._flow_index] if 0 <= self._flow_index < len(self.flows) else {}
        guess = cur.get("path") or str(_root() / "output" / (_safe_name(self._cur_title()) + ".gmtflow.json"))
        path, _ = QFileDialog.getSaveFileName(self, "保存工作流", guess, "工作流 (*.json)")
        if not path:
            return False
        return self._save_to(path)

    def _save_to(self, path: str) -> bool:
        try:
            Path(path).write_text(json.dumps(self.snapshot(), ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "GMT 绘图", "保存失败，原文件没有改动：\n" + str(exc))
            return False
        self.flows[self._flow_index]["path"] = str(path)
        self._set_dirty(False)
        self.touch(dirty=False)
        self.st_run.setText("已保存 " + Path(path).name)
        return True

    def open_file(self, path: str | None = None):
        if not path:
            path, _ = QFileDialog.getOpenFileName(self, "打开工作流", str(_root()), "工作流 (*.json)")
        if not path:
            return
        try:
            snap = json.loads(Path(path).read_text(encoding="utf-8"))
        except Exception as exc:
            QMessageBox.warning(self, "GMT 绘图", "这个文件读不了：\n" + str(exc))
            return
        if Path(path).resolve().parent == (_root() / "examples").resolve():
            for node in snap.get("nodes", []):
                fields = node.get("fields", {})
                for key, value in list(fields.items()):
                    if (key.endswith("_path") or key == "opt_G") and isinstance(value, str) and value.startswith("sample/"):
                        fields[key] = str(_root() / value)
            path = ""
        else:
            self._backup_if_ambiguous(Path(path), snap)
        if self.nodes or self._dirty:
            self._add_flow()
        f = self.flows[self._flow_index]
        f["path"] = str(path)
        self._undo.clear()
        self._redo.clear()
        self.load_snap(dict(snap, name=snap.get("name") or Path(path).stem.replace(".gmtflow", "")), persist=False)
        self._set_dirty(False)
        self.touch(dirty=False)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        narrow = self.width() < 1240
        self.btn_layout.setVisible(not narrow)
        self.btn_fit.setVisible(not narrow)
        self.btn_more.setVisible(narrow)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and getattr(self.canvas, "_wire", None):
            self.canvas._cancel_wire()
            return
        if event.key() == Qt.Key_Delete:
            self.delete_selection()
            return
        if event.matches(Qt.ControlModifier | Qt.Key_Return) or (event.key() in (Qt.Key_Return, Qt.Key_Enter) and event.modifiers() & Qt.ControlModifier):
            self.run_flow()
            return
        if event.key() == Qt.Key_Z and event.modifiers() & Qt.ControlModifier:
            self.undo()
            return
        if event.key() == Qt.Key_Y and event.modifiers() & Qt.ControlModifier:
            self.redo()
            return
        if event.key() == Qt.Key_S and event.modifiers() & Qt.ControlModifier:
            if event.modifiers() & Qt.ShiftModifier:
                self.save_as()
            else:
                self.save()
            return
        if event.key() == Qt.Key_C and event.modifiers() & Qt.ControlModifier:
            self.copy_sel()
            return
        if event.key() == Qt.Key_V and event.modifiers() & Qt.ControlModifier:
            self.paste_sel()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event):
        self._stash(self._flow_index)
        dirty = [f["title"] for f in self.flows if f.get("dirty")]
        if dirty and self._allow_persist:
            answer = QMessageBox.question(
                self, "GMT 绘图",
                "这些工作流还没保存成文件：" + "、".join(dirty) + "\n关闭后下次启动会自动恢复。现在关闭？",
            )
            if answer != QMessageBox.Yes:
                event.ignore()
                return
        self.touch(dirty=False)
        if self._job and self._job.isRunning():
            self.stop_job()
            self._job.wait(4000)
        event.accept()


def selftest_exit(kind: str, *, viewer_visible: bool = False, png_ok: bool = False, pdf_ok: bool = False, failed_nodes: int = 0) -> int:
    """缺图或读不出 PNG/PDF 时不能返回 0。缺网格时必须非 0，并且节点已被标成失败。"""
    if kind == "missing":
        return 2 if failed_nodes else 1
    if kind == "run":
        if not viewer_visible:
            return 3
        if not png_ok:
            return 4
        if not pdf_ok:
            return 5
        return 0
    return 0


def run(argv=None) -> int:
    argv = list(sys.argv if argv is None else argv)
    try:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("paperbot.gmt.plot")
    except Exception:
        pass
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    if "--selftest" in argv:
        os.environ["GMT_APP_NO_PERSIST"] = "1"
    app = QApplication(argv)
    app.setStyle("Fusion")
    font = QFont("Microsoft YaHei UI")
    font.setPixelSize(13)
    app.setFont(font)
    icon = _icon_file()
    if icon:
        app.setWindowIcon(QIcon(str(icon)))
    if "--selftest" in argv and "--audit" in argv:
        import desktop_checks
        return desktop_checks.run()
    if "--selftest" in argv and "--param-check" in argv:
        data = gmt_semantics.help_data()
        if len(data["params"]) != 2608 or len(data["modules"]) != 158:
            return 3
        window = MainWindow()
        try:
            window.open_file(str(_root() / "examples" / "meca.gmtflow.json"))
            node = next(n for n in window.nodes if n.module == "meca")
            window.select_node(node.id, False)
            for key, title in (("X","水平"), ("Y","垂直"), ("T","节面"), ("t","透明度")):
                if title not in help_text("meca", key):
                    return 4
            window.resize(1450,900)
            window.show()
            app.processEvents()
            for flag in ("T","X","t"):
                window.param_search.setText("-"+flag)
                app.processEvents()
                window.param_tabs.grab().save(str(server.OUTPUT/("ui_parameter_"+("lower_t" if flag=="t" else flag)+".png")))
            window.show_help("meca","T")
            app.processEvents()
            window.help_win.grab().save(str(server.OUTPUT/"ui_help_T.png"))
            next(b for b in window.common.findChildren(QPushButton) if b.text()=="双节面").click()
            return 0 if "-T0" in window.command.toPlainText().split() else 5
        finally:
            window._allow_persist = False
            window.close()
    if "--selftest" in argv and "--census" in argv:
        import contextlib
        if not getattr(sys, "frozen", False):
            sys.path.insert(0, str(server.ROOT / "packaging"))
        import census316
        with (server.OUTPUT / "census.log").open("w", encoding="utf-8") as log:
            with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                return census316.main(["--prepare"])
    win = MainWindow()
    win.show()
    if "--selftest" in argv:
        app.processEvents()
        win.resize(1440, 860)
        app.processEvents()
        img = next((n for n in win.nodes if n.module == "grdimage"), None)
        if img:
            win.select_node(img.id, False)
        app.processEvents()
        win.grab().save(str(server.OUTPUT / "ui_main.png"))
        win.open_script()
        app.processEvents()
        win.script_win.grab().save(str(server.OUTPUT / "ui_script.png"))
        if "--missing-grid" in argv:
            win.new_flow()
            win.add_node("grdcut", 80, 80, {
                "infile_path": str(server.ROOT / "sample" / "no_such_grid.grd"),
                "src_grid": "file",
                "region_w": "148", "region_e": "162", "region_s": "14", "region_n": "26",
            })
            app.processEvents()
            win.run_flow()
            if win._job:
                win._job.wait()
            app.processEvents()
            failed = [n for n in win.nodes if n.status == "error"]
            return selftest_exit("missing", failed_nodes=len(failed))
        if "--run" in argv:
            win.run_flow()
            if win._job:
                win._job.wait()
            app.processEvents()
            app.processEvents()
            win.grab().save(str(server.OUTPUT / "ui_main_ran.png"))
            (server.OUTPUT / "run.log").write_text(win.log.toPlainText(),encoding="utf8")
            if not win.viewer.isVisible() or win.viewer.tabs.count() < 1:
                return selftest_exit("run", viewer_visible=False)
            win.viewer.resize(1200, 780)
            app.processEvents()
            win.viewer.grab().save(str(server.OUTPUT / "ui_figure.png"))
            rec = win.viewer._current() or {}
            png = Path((rec.get("paths") or {}).get("png") or "")
            pdf = Path((rec.get("paths") or {}).get("pdf") or "")
            from pypdf import PdfReader
            image = QImage(str(png))
            png_ok = not image.isNull() and image.width() > 100 and image.height() > 100
            pdf_ok = False
            if pdf.is_file():
                pages = PdfReader(str(pdf)).pages
                pdf_ok = bool(pages) and all((stream := page.get_contents()) is not None and stream.get_data().strip()
                                             for page in pages)
            return selftest_exit("run", viewer_visible=True, png_ok=png_ok, pdf_ok=pdf_ok)
        return 0
    return app.exec_()


if __name__ == "__main__":
    try:
        raise SystemExit(run())
    except SystemExit:
        raise
    except Exception:
        err = traceback.format_exc()
        try:
            log = _root() / "output" / "desktop_error.txt"
            log.parent.mkdir(parents=True, exist_ok=True)
            log.write_text(err, encoding="utf-8")
        except Exception:
            pass
        if sys.platform == "win32" and "--selftest" not in sys.argv:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, err[-1500:], "GMT 绘图无法启动", 0x10)
        raise
