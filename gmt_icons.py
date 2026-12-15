# -*- coding: utf-8 -*-
"""按功能绘制的小图标。每种动作一个形状，不用同一个色块顶替。"""
from __future__ import annotations

from PyQt5.QtCore import Qt, QRectF, QPointF
from PyQt5.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF

_CACHE: dict[tuple, QIcon] = {}


def _pix(kind: str, size: int, color: str) -> QPixmap:
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing, True)
    c = QColor(color)
    pen = QPen(c, max(1.2, size / 12))
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    m = size
    a, b = m * 0.18, m * 0.82
    if kind == "new":
        p.drawRoundedRect(QRectF(a, a * 0.8, b - a, b - a), 2, 2)
        p.drawLine(QPointF(a + 2, a * 1.6), QPointF(b - 2, a * 1.6))
    elif kind == "open":
        p.drawRoundedRect(QRectF(a, a + 3, b - a, b - a - 3), 2, 2)
        p.drawLine(QPointF(a, a + 5), QPointF(a + 5, a + 1))
        p.drawLine(QPointF(a + 5, a + 1), QPointF(a + 9, a + 1))
        p.drawLine(QPointF(a + 9, a + 1), QPointF(a + 11, a + 5))
    elif kind == "save":
        p.drawRoundedRect(QRectF(a, a, b - a, b - a), 2, 2)
        p.setBrush(c)
        p.drawRect(QRectF(a + 3, a, 6, 4))
        p.setBrush(Qt.NoBrush)
        p.drawRect(QRectF(m * 0.32, m * 0.48, m * 0.36, m * 0.28))
    elif kind == "undo":
        p.drawArc(QRectF(a + 2, a, b - a - 2, b - a), 40 * 16, 220 * 16)
        p.drawLine(QPointF(a + 2, m * 0.42), QPointF(a + 2, a))
        p.drawLine(QPointF(a + 2, a), QPointF(a + 6, a + 1))
    elif kind == "redo":
        p.drawArc(QRectF(a, a, b - a - 2, b - a), -40 * 16, -220 * 16)
        p.drawLine(QPointF(b - 2, m * 0.42), QPointF(b - 2, a))
        p.drawLine(QPointF(b - 2, a), QPointF(b - 6, a + 1))
    elif kind == "layout":
        p.drawRoundedRect(QRectF(a, a, 5, 4), 1, 1)
        p.drawRoundedRect(QRectF(a + 8, a + 2, 5, 4), 1, 1)
        p.drawRoundedRect(QRectF(a + 4, a + 8, 5, 4), 1, 1)
        p.drawLine(QPointF(a + 5, a + 2), QPointF(a + 8, a + 4))
    elif kind == "fit":
        for x, y, dx, dy in ((a, a, 4, 0), (a, a, 0, 4), (b, a, -4, 0), (b, a, 0, 4), (a, b, 4, 0), (a, b, 0, -4), (b, b, -4, 0), (b, b, 0, -4)):
            p.drawLine(QPointF(x, y), QPointF(x + dx, y + dy))
    elif kind == "run":
        p.setBrush(c)
        p.drawPolygon(QPointF(a + 1, a), QPointF(a + 1, b), QPointF(b, m / 2))
    elif kind == "stop":
        p.setBrush(c)
        p.drawRoundedRect(QRectF(a + 1, a + 1, b - a - 2, b - a - 2), 2, 2)
    elif kind == "view":
        p.drawEllipse(QRectF(a, m * 0.32, b - a, m * 0.36))
        p.setBrush(c)
        p.drawEllipse(QRectF(m * 0.42, m * 0.42, m * 0.16, m * 0.16))
    elif kind == "code":
        p.drawLine(QPointF(m * 0.42, a), QPointF(a, m / 2))
        p.drawLine(QPointF(a, m / 2), QPointF(m * 0.42, b))
        p.drawLine(QPointF(m * 0.58, a), QPointF(b, m / 2))
        p.drawLine(QPointF(b, m / 2), QPointF(m * 0.58, b))
    elif kind == "preview":
        p.drawRoundedRect(QRectF(a, a + 2, b - a, b - a - 2), 2, 2)
        p.drawLine(QPointF(a + 2, m * 0.62), QPointF(m * 0.42, m * 0.4))
        p.drawLine(QPointF(m * 0.42, m * 0.4), QPointF(m * 0.58, m * 0.55))
        p.drawLine(QPointF(m * 0.58, m * 0.55), QPointF(b - 2, m * 0.32))
    elif kind == "grid":
        p.drawRect(QRectF(a, a, b - a, b - a))
        p.drawLine(QPointF(m / 2, a), QPointF(m / 2, b))
        p.drawLine(QPointF(a, m / 2), QPointF(b, m / 2))
    elif kind == "map":
        p.drawEllipse(QRectF(a, a, b - a, b - a))
        p.drawArc(QRectF(m * 0.32, a, m * 0.36, b - a), 0, 360 * 16)
        p.drawLine(QPointF(a, m / 2), QPointF(b, m / 2))
    elif kind == "table":
        p.drawRect(QRectF(a, a, b - a, b - a))
        p.drawLine(QPointF(a, m * 0.4), QPointF(b, m * 0.4))
        p.drawLine(QPointF(a, m * 0.6), QPointF(b, m * 0.6))
        p.drawLine(QPointF(m * 0.4, a), QPointF(m * 0.4, b))
    elif kind == "pot":
        p.drawLine(QPointF(a, m * 0.55), QPointF(m * 0.35, m * 0.35))
        p.drawLine(QPointF(m * 0.35, m * 0.35), QPointF(m * 0.55, m * 0.7))
        p.drawLine(QPointF(m * 0.55, m * 0.7), QPointF(b, m * 0.3))
    elif kind == "seis":
        p.setBrush(c)
        p.drawChord(QRectF(a, a, b - a, b - a), 45 * 16, 180 * 16)
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(QRectF(a, a, b - a, b - a))
    elif kind == "misc":
        p.drawEllipse(QRectF(m * 0.36, m * 0.36, m * 0.28, m * 0.28))
        for i in range(8):
            ang = i * 45
            p.save()
            p.translate(m / 2, m / 2)
            p.rotate(ang)
            p.drawLine(QPointF(0, -m * 0.22), QPointF(0, -m * 0.38))
            p.restore()
    elif kind == "cpt":
        p.setPen(Qt.NoPen)
        cols = ["#1d4e89", "#2a9d8f", "#e9c46a", "#e76f51"]
        w = (b - a) / 4
        for i, col in enumerate(cols):
            p.setBrush(QColor(col))
            p.drawRect(QRectF(a + i * w, a + 2, w + 0.5, b - a - 4))
    elif kind == "coast":
        p.drawEllipse(QRectF(a, a, b - a, b - a))
        p.drawLine(QPointF(a + 2, m * 0.62), QPointF(m * 0.4, m * 0.45))
        p.drawLine(QPointF(m * 0.4, m * 0.45), QPointF(m * 0.62, m * 0.58))
        p.drawLine(QPointF(m * 0.62, m * 0.58), QPointF(b - 2, m * 0.4))
    elif kind == "image":
        p.drawRoundedRect(QRectF(a, a, b - a, b - a), 2, 2)
        p.setBrush(c)
        p.drawEllipse(QRectF(a + 2, a + 2, 3, 3))
        p.setBrush(Qt.NoBrush)
        p.drawLine(QPointF(a + 1, b - 3), QPointF(m * 0.45, m * 0.48))
        p.drawLine(QPointF(m * 0.45, m * 0.48), QPointF(b - 1, b - 4))
    elif kind == "point":
        p.setBrush(c)
        p.drawEllipse(QRectF(m * 0.38, m * 0.2, m * 0.24, m * 0.24))
        p.drawLine(QPointF(m / 2, m * 0.44), QPointF(m / 2, b))
    elif kind == "star":
        p.setBrush(c)
        cx = cy = m / 2
        pts = []
        import math
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            r = m * (0.38 if i % 2 == 0 else 0.16)
            pts.append(QPointF(cx + r * math.cos(ang), cy + r * math.sin(ang)))
        p.drawPolygon(QPolygonF(pts))
    elif kind == "help":
        p.drawEllipse(QRectF(a, a, b - a, b - a))
        p.drawText(QRectF(0, 0, m, m), Qt.AlignCenter, "?")
    elif kind == "region":
        p.drawRect(QRectF(a, a + 2, b - a, b - a - 4))
        p.drawLine(QPointF(a, m / 2), QPointF(b, m / 2))
        p.drawLine(QPointF(m / 2, a + 2), QPointF(m / 2, b - 2))
    elif kind == "proj":
        p.drawEllipse(QRectF(a, a + 2, b - a, (b - a) * 0.72))
        p.drawLine(QPointF(a, m * 0.55), QPointF(b, m * 0.55))
    else:
        p.drawEllipse(QRectF(a, a, b - a, b - a))
    p.end()
    return pix


def icon(kind: str, size: int = 16, color: str = "#2f6fed") -> QIcon:
    key = (kind, size, color)
    if key not in _CACHE:
        _CACHE[key] = QIcon(_pix(kind, size, color))
    return _CACHE[key]


def module_kind(name: str) -> str:
    if name in ("grdimage", "grdview", "image", "grdmix"):
        return "image"
    if name in ("coast", "basemap", "pscoast"):
        return "coast"
    if name in ("colorbar", "makecpt", "grd2cpt"):
        return "cpt"
    if name in ("plot", "plot3d", "text", "events"):
        return "point"
    if name in ("meca", "coupe", "sac", "segy"):
        return "seis"
    if name.startswith("grd") or name in ("surface", "xyz2grd", "nearneighbor", "triangulate"):
        return "grid"
    if name in ("gmtmath", "gmtconvert", "gmtselect", "blockmean", "blockmedian", "blockmode"):
        return "table"
    if name in ("gravfft", "grdfft", "talwani2d", "talwani3d", "gmtflexure"):
        return "pot"
    return "misc"


def group_kind(label: str) -> str:
    return {
        "常用模块": "star",
        "最近使用": "undo",
        "网格处理": "grid",
        "地图绘制": "map",
        "表格处理": "table",
        "位场分析": "pot",
        "地震与航迹": "seis",
        "会话与其他": "misc",
    }.get(label, "misc")
