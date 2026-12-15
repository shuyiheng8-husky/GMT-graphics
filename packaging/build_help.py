# -*- coding: utf-8 -*-
"""生成 gmt_help_zh.json：158 个模块、2608 个参数、位置参数和界面专用字段的中文帮助。

输入：
  work/census/worklist.json   去重后的 1259 段参数原文及其使用位置
  work/census/zh_*.tsv        对应的中文说明（id<TAB>中文）
  work/census/gmt_src.json    gmt <mod> -? 的完整语法和原文
  work/review/GMT_158模块与2608参数验收底表.json  模块中文名、分类、简介
  module_catalog.json         位置参数、控件类型、用法行
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CENSUS = ROOT / "work" / "census"
REVIEW = ROOT / "work" / "review" / "GMT_158模块与2608参数验收底表.json"
OUT = ROOT / "gmt_help_zh.json"

_PREFIX = re.compile(r"^（(?:目录无说明|说明不完整|目录误把用法行当说明)）")
_MISGRAB = "（目录误抓）"

SAMPLE = {
    "west": "148", "east": "162", "south": "14", "north": "26",
    "xinc": "10m", "yinc": "10m", "inc": "10m", "dx": "1", "dy": "1",
    "file": "data.txt", "table": "data.txt", "grid": "in.nc", "grdfile": "in.nc",
    "outgrid": "out.nc", "outfile": "out.txt", "ingrid": "in.nc", "cpt": "geo",
    "width": "12c", "height": "8c", "scale": "1", "pen": "0.5p,black",
    "fill": "gray", "color": "black", "color1": "white", "color2": "black",
    "azim": "315", "azimuth": "45", "angle": "30", "radius": "20k", "dist": "10k",
    "min": "0", "max": "100", "low": "0", "high": "100", "zlo": "0", "zhi": "100",
    "value": "0", "n": "3", "level": "0", "size": "0.2c", "length": "100k",
    "xshift": "2c", "yshift": "2c", "transp": "50", "transparency": "50",
    "lon": "150", "lat": "20", "plon": "150", "plat": "60", "prot": "1.5",
    "nodata": "-9999", "cols": "0,1", "rows": "0:9", "record": "3d",
    "colinfo": "g", "period": "360", "gap": "d10k", "limits": "0/100",
    "time": "2000-01-01T", "date": "2020-01-01T", "prefix": "out", "template": "out_%d.nc",
    "TAG": "MGD77", "list": "list.txt", "name": "out", "title": "Title",
    "density": "2670", "dpi": "300", "upper_age": "180", "smooth": "4",
    "offset": "0", "weight": "1", "unit": "k", "z-scl": "1", "resolution": "l",
    "type": "a", "mode": "0", "args": "a", "format": "a", "t0": "0",
    "pattern": "NaN", "regexp": "^#", "driver": "GTiff", "rottable": "rot.txt",
    "ID1": "PAC", "ID2": "MBL", "master": "a", "refpoint": "TR", "polygontable": "poly.txt",
    "min_area": "100", "base": "0", "zm": "2", "limit": "10", "trktable": "track.txt",
    "fieldabbrev": "depth", "nsamp": "1000", "ntraces": "10", "header": "c", "column": "2",
    "d_km": "5", "includefile": "init.sh", "timefile": "times.txt", "contours": "cont.txt",
    "indextable": "index.txt", "col": "2", "rhom": "3300", "rhol": "2800", "rhow": "1030",
    "wd": "4000", "defaultsfile": "gmt.conf", "thickness": "10k", "xy_file": "xy.txt",
    "tolerance": "1k", "val": "10", "nodefile": "nodes.txt", "maskgrid": "mask.nc",
    "mgal_at_45": "980619.9203", "rho_l": "2800", "rho_h": "2400", "slopegrid": "slope.nc",
    "line1": "line.txt", "BC": "g", "margins": "1c", "n_model": "3", "clearance": "0.2c",
    "xmin": "0", "xmax": "100", "empty": "NaN", "dt": "1", "alpha": "2", "clip": "1",
    "dev": "0.5", "slop": "0.001", "scl": "2", "condition_#": "1e6", "nx_min": "5",
    "track": "t1.xyz", "fields": "lon,lat,depth", "flags": "t", "symbol": "c",
    "symmetry": "a", "listfile": "list.txt", "closedfile": "poly.txt", "Te": "20k",
    "driftfile": "drift.txt", "stem": "out", "t_fix": "0", "t_zero": "0", "njobs": "4",
}


def _strip_optional(text: str) -> str:
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r"\[[^\[\]]*\]", "", text)
    return text


def _first_choice(text: str) -> str:
    # -Df|b -> -Df ; <a>|<b> -> <a>
    return re.sub(r"([^\s/|]+)(\|[^\s/<>]+)+", r"\1", text)


def sample(syntax: str) -> tuple[str, bool]:
    s = _first_choice(_strip_optional(syntax.split()[0] if syntax else ""))
    left = False

    def rep(m):
        nonlocal left
        key = m.group(1)
        if key in SAMPLE:
            return SAMPLE[key]
        left = True
        return m.group(0)

    s = re.sub(r"<([^<>]+)>", rep, s)
    return s.replace("⏎", "").replace("…", ""), left


def _unit(full: str, syntax: str, placeholders: set[str]) -> str:
    d = " " + full.lower() + " "
    s = syntax.lower()
    bits = []
    if placeholders & {"pen"}:
        bits.append("笔宽默认单位 p（点，1p≈0.35 mm），也可写 c/i")
    if placeholders & {"fill", "color", "color1", "color2"}:
        bits.append("颜色：名称、R/G/B（各 0–255）、#rrggbb 或 0–255 灰度")
    if placeholders & {"west", "east", "south", "north"}:
        bits.append("与数据坐标一致；地理数据为十进制度，也可写 度:分:秒")
    if placeholders & {"xinc", "inc"} or "xinc" in s:
        bits.append("与数据坐标一致；地理数据可附 m（弧分）或 s（弧秒），如 10m")
    if re.search(r"c\|i\|p|\(cm\)|cm, inch|inch, or point", full, re.I):
        bits.append("图上长度：c 厘米、i 英寸、p 点；不写时按 PROJ_LENGTH_UNIT（厘米）")
    if re.search(r"e\|f\|k\|m\|n\|u|\(meter\), f \(foot\)|e \(meter\)", full, re.I):
        bits.append("距离可附单位 e 米、f 英尺、k 公里、M 英里、n 海里、u 测量英尺；地理数据还可 d 度、m 弧分、s 弧秒")
    if "degree" in d and not any("度" in b for b in bits):
        bits.append("度")
    if " km" in d or "(km)" in d or "in km" in d:
        bits.append("公里")
    elif " meter" in d or " in m " in d or "(m)" in d:
        bits.append("米")
    colorish = bool(placeholders & {"fill", "color", "color1", "color2"})
    if ("dpi" in d or "dots-per-inch" in d) and not colorish:
        bits.append("dpi（每英寸点数）")
    if ("percent" in d or "%" in full) and not colorish:
        bits.append("百分比")
    if "kg/m^3" in d or "kg/m" in d:
        bits.append("kg/m³（或 g/cm³）")
    if "mgal" in d:
        bits.append("mGal（毫伽）")
    if "ntesla" in d or " nt " in d:
        bits.append("nT（纳特斯拉）")
    if "m.y." in d or "myr" in d or " years" in d:
        bits.append("年；可附 k（千年）或 M（百万年）")
    if re.search(r"in seconds|seconds per|\(seconds\)|sec per", d):
        bits.append("秒")
    if " pa " in d or "pa*m" in d or "pa s" in d:
        bits.append("Pa（帕斯卡）")
    if placeholders & {"file", "table", "grid", "outgrid", "outfile", "grdfile", "template", "list"} and not bits:
        bits.append("文件路径，无物理单位")
    seen, out = set(), []
    for b in bits:
        if b not in seen:
            seen.add(b)
            out.append(b)
    return "；".join(out) if out else "无物理单位，按语法填写代码或数值"


def _range(full: str, placeholders: set[str], switch: bool) -> str:
    if switch:
        return "开关，无取值范围"
    m = re.search(r"between\s+(-?[\d.]+)\s+(?:and|-)\s+(-?[\d.]+)", full, re.I)
    if m:
        return f"{m.group(1)} 到 {m.group(2)}"
    m = re.search(r"\b(0-255|0-100|0-1|0-360|-1 to \+1|1 and 2|\[0,1\])\b", full)
    if m:
        return m.group(1).replace(" to ", " 到 ").replace(" and ", " 到 ").replace("-", " 到 ", 1) if m.group(1) != "-1 to +1" else "-1 到 +1"
    if "odd number" in full:
        return "必须是奇数"
    if "radix 2" in full or "power of 2" in full:
        return "必须是 2 的幂"
    if "must be positive" in full.lower():
        return "必须为正数"
    if placeholders & {"west", "east", "south", "north"}:
        return "西 < 东，南 < 北；纬度在 -90 到 90 之间"
    if placeholders & {"azim", "azimuth"}:
        return "0 到 360 度"
    if placeholders & {"transp", "transparency"}:
        return "0 到 100"
    return "GMT 没有硬性上下限，须与数据范围和其他参数一致"


def _depends(full: str, flag: str) -> tuple[str, list[str], list[str]]:
    need = set()
    for pat in (r"requires?\s+(?:the\s+)?-([A-Za-z])", r"in conjunction with (?:the\s+)?-([A-Za-z])",
                r"with -([A-Za-z]) only", r"only (?:used|applicable|valid) (?:with|if|when) -([A-Za-z])",
                r"must also (?:specify|give|set) (?:a \w+ (?:with )?)?-([A-Za-z])", r"\(requires -([A-Za-z])"):
        need |= set(re.findall(pat, full, re.I))
    clash = set(re.findall(r"cannot be (?:used|combined) with -([A-Za-z])", full, re.I))
    clash |= set(re.findall(r"not allowed (?:with|for) -([A-Za-z])", full, re.I))
    need.discard(flag)
    clash.discard(flag)
    parts = []
    if need:
        parts.append("需要同时设置 " + "、".join("-" + x for x in sorted(need)))
    if clash:
        parts.append("不能与 " + "、".join("-" + x for x in sorted(clash)) + " 同时使用")
    return ("；".join(parts) if parts else "没有必须同时设置的其他选项"), sorted(need), sorted(clash)


def _errors(flag: str, syntax: str, placeholders: set[str], switch: bool, need: list[str], clash: list[str], required: bool,
            alts: list[str] | None = None) -> str:
    tips = []
    body = _strip_optional(syntax)
    if switch:
        tips.append(f"这是开关，勾选即写入 -{flag}，不要再附加数值")
    else:
        tips.append(f"框里只填 -{flag} 后面的部分，不要重复写 -{flag}")
    if required:
        tips.append("这是必填项，留空时 GMT 报 Syntax error 并退出")
    if alts:
        tips.append("与 " + "、".join("-" + a for a in alts) + " 二选一，两者都不填时 GMT 报 Syntax error 并退出")
    if placeholders & {"west", "east", "south", "north"}:
        tips.append("西界须小于东界、南界小于北界；跨 180° 经线时写成 176/190 这种连续形式")
    if placeholders & {"file", "table", "grid", "grdfile", "list"}:
        tips.append("文件不存在或路径写错时 GMT 报 Cannot find file / No such file")
    if placeholders & {"outgrid", "outfile", "template"}:
        tips.append("输出文件不要与输入同名，否则会覆盖原数据")
    if placeholders & {"pen"}:
        tips.append("笔写成 宽度,颜色,线型（如 0.5p,black），用逗号分隔")
    if placeholders & {"fill", "color"}:
        tips.append("颜色分量 R/G/B 各在 0–255，用斜杠分隔")
    if "/" in body and not placeholders & {"pen"}:
        tips.append("多个数值之间用斜杠 / 分隔，不要用逗号或空格")
    if "+" in syntax:
        tips.append("+ 修饰符紧跟在值后面，中间不留空格")
    if need:
        tips.append("忘了同时设置 " + "、".join("-" + x for x in need) + " 时，GMT 会拒绝或忽略本项")
    if clash:
        tips.append("与 " + "、".join("-" + x for x in clash) + " 同用会报错")
    if len(tips) < 3:
        tips.append(f"格式与语法不符时 GMT 报「Option -{flag}: ...」并退出，先核对拼写和分隔符")
    return "；".join(tips) + "。"


def _unset(zh: str, flag: str, switch: bool, required: bool, alts: list[str] | None = None) -> str:
    if required:
        return f"必填。不填时 GMT 拒绝运行并提示缺少 -{flag}。"
    if alts:
        other = "、".join("-" + a for a in alts)
        return f"与 {other} 二选一：两者至少填一个；都不填时 GMT 拒绝运行。"
    for clause in re.split(r"[；。，]", zh):
        if re.search(r"默认(?!方位|为基础)", clause):
            return f"不写入 -{flag}；{clause.strip()}。"
    if switch:
        return f"不勾选就不写入 -{flag}，GMT 按不启用该功能处理。"
    return f"留空就不写入 -{flag}，GMT 使用其内部默认行为（原文没有写明默认值）。"


_COMMON_LOWER = set("bcdefghijlnopqrstwx")
_REQUIRED_LOWER = {"nswing": {"t"}}


def _usage_flags(name: str, usage: str) -> tuple[set[str], dict[str, set[str]]]:
    """从用法行找出必填开关和二选一开关。

    只看用法摘要（到 [--PAR=<value>] 为止，后面是逐项说明）；GMT 用法里少写 "[" 的地方
    （如 -A<audiofile>[+e]]、-S[b|c]]）方括号净数为负，按可选处理；"-F<color> | -W" 是二选一。
    """
    cut = usage.find("[--PAR=<value>]")
    if cut >= 0:
        usage = usage[:cut]
    depth, req, order, groups = 0, set(), [], []
    pending_or = False
    for tok in usage.replace("⏎", " ").split():
        start = depth
        net = tok.count("[") - tok.count("]")
        depth = max(0, depth + net)
        if tok == "|" and start == 0:
            pending_or = True
            continue
        if start != 0 or not (tok.startswith("-") and len(tok) > 1 and tok[1].isalpha()):
            pending_or = False
            continue
        flag = tok[1]
        if net < 0 or (flag in _COMMON_LOWER and flag not in _REQUIRED_LOWER.get(name, set())):
            pending_or = False
            continue
        if pending_or and order and order[-1] != flag:
            prev = order[-1]
            grp = next((g for g in groups if prev in g), None)
            if grp is None:
                grp = {prev}
                groups.append(grp)
            grp.add(flag)
        req.add(flag)
        order.append(flag)
        pending_or = False
    oneof = {f: g - {f} for g in groups for f in g}
    return req - set(oneof), oneof


FIELD_HELP = {
    "region_w": ("地图范围的西界（最小经度或最小 x）", "填数字，如 148；地理数据为十进制度", "度（地理）或数据单位", "须小于东界；跨 180° 时东界可写大于 180，如 176 与 190", "四个边界都空时不写 -R，由上游或数据决定范围", "四个边界与 -R 同步：改这里，高级页的 -R 跟着改", "148"),
    "region_e": ("地图范围的东界（最大经度或最大 x）", "填数字，如 162", "度（地理）或数据单位", "须大于西界", "四个边界都空时不写 -R", "与 -R 同步", "162"),
    "region_s": ("地图范围的南界（最小纬度或最小 y）", "填数字，如 14", "度（地理）或数据单位", "-90 到 90，且小于北界", "四个边界都空时不写 -R", "与 -R 同步", "14"),
    "region_n": ("地图范围的北界（最大纬度或最大 y）", "填数字，如 26", "度（地理）或数据单位", "-90 到 90，且大于南界", "四个边界都空时不写 -R", "与 -R 同步", "26"),
    "proj_code": ("地图投影类型，决定 -J 的代号", "从下拉框选择；选「不写入投影」则不写 -J", "无", "列表中的投影", "不写 -J，成图模块会沿用上游或报缺投影", "选定后下面出现该投影需要的参数；必填项缺失时阻止出图", "M（墨卡托）"),
    "proj_lon0": ("投影中央经线（经度原点）", "填十进制度，如 155", "度", "-360 到 360", "可选时留空用 GMT 默认（区域中央）；必填时阻止出图", "兰勃特、阿尔伯斯、等距圆锥、方位类投影必填", "155（合成 -JL155/20/15/25/12c）"),
    "proj_lat0": ("投影原点纬度", "填十进制度，如 20", "度", "-90 到 90", "可选时留空用 GMT 默认；必填时阻止出图", "圆锥与方位投影必填", "20（合成 -JL155/20/15/25/12c）"),
    "proj_lat1": ("圆锥投影第一条标准纬线", "填十进制度，如 15", "度", "-90 到 90，与第二条不同", "兰勃特/阿尔伯斯/等距圆锥必填，缺了阻止出图", "须与第二条标准纬线一起填写", "15（与其他项合成 -JL155/20/15/25/12c）"),
    "proj_lat2": ("圆锥投影第二条标准纬线", "填十进制度，如 25", "度", "-90 到 90，与第一条不同", "必填，缺了阻止出图", "须与第一条标准纬线一起填写", "25（合成 -JL155/20/15/25/12c）"),
    "proj_horizon": ("方位投影的地平距离（从中心算起显示的最大角距）", "填度数，如 60", "度", "0 到 180（正射投影不超过 90）", "留空用 GMT 默认（正射 90°，其余 180°）", "只用于方位类投影", "60"),
    "proj_zone": ("UTM 带号", "填 1–60 的数字，南半球加 S，如 51 或 51S", "无", "1 到 60", "UTM 必填，缺了阻止出图", "只用于 UTM", "51（合成 -JU51/12c）"),
    "proj_size_mode": ("按图宽还是按比例尺确定地图大小", "选「按图宽」写成 -JL…/12c；选「按比例尺」写成小写代号 -Jl…/1:5000000", "无", "两种之一", "默认按图宽", "改变后下面的输入框随之切换", "按图宽"),
    "proj_scale": ("地图比例尺", "写成 1:5000000，或每度多少厘米如 0.5", "1:分母，或 cm/度", "正数", "按比例尺模式下必填", "只在「按比例尺」模式下生效", "1:5000000"),
    "proj_height": ("线性投影的图高", "填数字，单位同图宽", "c 或 i", "正数", "留空则按比例自动", "只用于线性直角投影 X", "8"),
    "width_cm": ("地图宽度", "用微调框设置，默认 12", "由右侧单位决定（cm 或 inch）", "1 到 60", "默认 12", "写在 -J 末尾，如 -JM12c", "12（合成 -JM12c）"),
    "width_unit": ("图宽单位", "cm 写 c，inch 写 i", "c / i", "两种之一", "默认 cm", "与图宽一起写入 -J", "cm"),
    "cpt_name": ("色标名称或 CPT 文件", "在列表中点选或搜索；也可导入 .cpt 文件", "无", "GMT 内置色标、cpt-city 或本地 CPT", "成图模块默认 turbo", "与上游 makecpt 连线时，以连线的色标为准；只改颜色不改数据", "geo"),
    "cpt_range": ("色标覆盖的数值范围（-T）", "写成 最小/最大 或 最小/最大/步长", "与数据 z 单位相同", "最小 < 最大", "留空则 makecpt 用色标自身范围", "等同 -T", "-8000/2000/500"),
    "hillshade": ("是否用上游阴影网格（-I）", "勾选即使用；没有连线时 GMT 按默认方位自动计算", "无", "开关", "不勾选不加阴影", "等同 -I", "勾选"),
    "show_frame": ("是否画经纬网和边框（-Baf）", "勾选即写入 -Baf", "无", "开关", "默认勾选", "等同 -B", "勾选"),
    "azimuth": ("光照方位角", "0–360 的整数，315 表示西北光照", "度", "0 到 360", "默认 315", "等同 grdgradient -A", "315"),
    "pen_w": ("海岸线笔宽", "填数字，如 0.5", "p（点）", "大于 0", "默认 0.5", "等同 coast -W", "0.5"),
    "bar_pos": ("色标条位置", "选底部水平或右侧垂直", "无", "两种之一", "默认底部水平", "等同 colorbar -D", "底部 · 水平"),
    "infile_path": ("主输入文件（网格或数据文件）的路径", "点「浏览」选择，或粘贴路径；中文路径会自动中转", "文件路径", "必须是存在的文件", "没有上游连线且留空时，节点无法运行", "有上游连线时可选择用连线或用文件", "relief.nc"),
    "table_path": ("输入表格文件的路径", "点「浏览」选择；每行一条记录，列用空格或逗号分隔", "文件路径", "必须是存在的文本或二进制表", "没有上游连线且留空时，节点无法运行", "有上游连线时可选择用连线或用文件", "points.txt"),
    "intensity_path": ("阴影（光照强度）网格的路径", "点「浏览」选择 grdgradient 生成的网格", "文件路径", "取值一般在 -1 到 1", "留空且未连线时不加阴影", "填写后自动启用 -I", "shade.nc"),
    "comp2_path": ("第二分量网格的路径（如向量的 v 分量）", "点「浏览」选择", "文件路径", "与第一分量同范围同间距", "必填，缺了无法运行", "与主网格一起使用", "v.nc"),
    "subcmd": ("子命令或位置参数，原样放进命令", "按模块要求填写，空格分隔", "无", "见模块说明", "留空则不写", "原样传给 GMT，不做解析", "MAP_FRAME_TYPE plain"),
    "extra_pos": ("额外位置参数，原样放进命令", "按模块要求填写，空格分隔", "无", "见模块说明", "留空则不写", "原样传给 GMT", "ADD"),
    "out_file": ("输出文件名", "填文件名，扩展名决定格式，如 .nc、.txt", "文件路径", "合法文件名", "留空时软件自动命名", "下游节点通过连线读取它", "out.nc"),
}

POS_HELP = {
    "table": ("输入表格或数据文件，每行一条记录", "表格文件路径", "data.txt"),
    "infile": ("输入文件（网格、立方体或模块要求的专用文件）", "文件路径", "in.nc"),
    "infile2": ("第二个输入文件", "文件路径", "in2.nc"),
    "infile3": ("第三个输入文件", "文件路径", "in3.nc"),
    "cruises": ("要处理的 MGD77 航次：航次编号或 .mgd77/.nc 文件名，空格分隔", "航次标识", "01010013"),
    "tracks": ("参与计算的测线文件，按顺序空格分隔", "文件名", "t1.xyz t2.xyz"),
    "tag": ("x2sys 系统标签 TAG（字母数字），后续 x2sys 命令都用它", "名称", "MGD77"),
    "mainscript": ("动画或批处理的主脚本，每一帧或每个作业运行一次", "脚本文件路径", "main.sh"),
    "extra_pos": ("额外位置参数，原样放进命令", "文本", "ADD"),
}


def main() -> int:
    work = json.loads((CENSUS / "worklist.json").read_text(encoding="utf-8"))
    zh = {}
    for f in sorted(glob.glob(str(CENSUS / "zh_*.tsv"))):
        for line in Path(f).read_text(encoding="utf-8").splitlines():
            if line.strip():
                i, t = line.split("\t", 1)
                zh[int(i)] = t.strip()
    src = json.loads((CENSUS / "gmt_src.json").read_text(encoding="utf-8"))
    review = json.loads(REVIEW.read_text(encoding="utf-8"))
    cat = json.loads((ROOT / "module_catalog.json").read_text(encoding="utf-8"))
    mods = {m["name"]: m for m in cat["modules"]}

    missing = [w["id"] for w in work if w["id"] not in zh]
    if missing:
        print("缺翻译:", missing[:20])
        return 1

    params, skipped = {}, []
    for w in work:
        text = zh[w["id"]]
        misgrab = text.startswith(_MISGRAB)
        text = _PREFIX.sub("", text)
        for use in w["uses"]:
            name, flag = use.split(":")
            mod = mods.get(name) or {}
            opt = next((o for o in mod.get("options") or [] if o.get("flag") == flag), {})
            s = (src.get(name) or {}).get("options", {}).get(flag, {})
            syntax = (s.get("syntax") or f"-{flag}").replace("⏎ …", "").replace("⏎", "")
            full = s.get("text") or w.get("full") or w.get("doc") or ""
            ph = set(re.findall(r"<([^<>]+)>", _strip_optional(syntax)))
            switch = opt.get("type") == "checkbox" or not re.search(r"[<A-Za-z|]", syntax[2:] if len(syntax) > 2 else "")
            usage = mod.get("usage") or ""
            req_flags, oneof = _usage_flags(name, usage.split(" ", 2)[-1] if usage else "")
            required = flag in req_flags
            alts = sorted(oneof.get(flag, set()))
            dep, need, clash = _depends(full, flag)
            ex, left = sample(syntax)
            example = f"gmt {name} … {ex}" + ("（尖括号处换成实际值）" if left else "")
            if misgrab:
                skipped.append(use)
            params[use] = {
                "zh": text,
                "syntax": syntax,
                "fill": ("勾选「写入这个开关」即写入 " + syntax if switch else f"在框里填 -{flag} 后面的部分；完整语法：{syntax}"),
                "unit": _unit(full, syntax, ph),
                "range": _range(full, ph, switch),
                "unset": _unset(text, flag, switch, required, alts),
                "depends": dep,
                "example": example,
                "errors": _errors(flag, syntax, ph, switch, need, clash, required, alts),
                "orig": full or "（GMT 没有为该选项单独给出说明）",
                "required": required,
                "oneof": alts,
                "skip": misgrab,
            }

    modules = {}
    for row in review["modules"]:
        name = row["module"]
        mod = mods.get(name) or {}
        modules[name] = {
            "cn": {"segy": "SEG-Y 地震剖面", "segyz": "SEG-Y 三维剖面"}.get(name, row["cn"]),
            "category": row["category"],
            "brief": row["brief"],
            "title_en": (src.get(name) or {}).get("title") or mod.get("title") or "",
            "usage": (mod.get("usage") or "").replace("⏎ ", "").replace("⏎", ""),
            "positive": row.get("positive") or "",
            "boundary": row.get("boundary") or "",
        }

    positionals = {}
    for name, mod in mods.items():
        for p in mod.get("positionals") or []:
            base = POS_HELP.get(p["id"], POS_HELP["infile"])
            label = p.get("label") or base[0]
            req = bool(p.get("required"))
            positionals[f"{name}:{p['id']}"] = {
                "zh": f"{label}。{base[0]}。",
                "syntax": f"gmt {name} <{p['id']}> …",
                "fill": "点「浏览」选择文件，或从上游节点连线" if p.get("type") == "file" else "在框里按示例填写，多个用空格分隔",
                "unit": base[1],
                "range": "必须是存在且格式正确的文件" if p.get("type") == "file" else "见示例",
                "unset": "必填，留空时节点无法运行" if req else "可选，留空则不写入",
                "depends": "与本模块的其他输入一起使用",
                "example": f"gmt {name} {base[2]} …",
                "errors": "路径写错或文件不存在时 GMT 报 Cannot find file；文件类型不符（如把表格当网格）时 GMT 报读取错误。",
                "orig": f"positional <{p['id']}> in: {(mod.get('usage') or '').split('⏎')[0][:160]}",
                "required": req,
                "skip": False,
            }

    fields = {}
    for key, (zh_, fill, unit, rng, unset, dep, ex) in FIELD_HELP.items():
        fields[key] = {"zh": zh_, "fill": fill, "unit": unit, "range": rng, "unset": unset,
                       "depends": dep, "example": ex,
                       "errors": "数值格式错误或超出范围时软件会在投影卡片里标红提示，并阻止出图。",
                       "orig": "界面专用字段，由软件换算为 GMT 参数"}

    data = {"version": "4.7", "modules": modules, "params": params,
            "positionals": positionals, "fields": fields, "skipped": sorted(skipped)}
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"modules={len(modules)} params={len(params)} positionals={len(positionals)} fields={len(fields)} skipped={skipped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
