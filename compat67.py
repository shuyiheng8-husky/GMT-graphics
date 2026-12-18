"""Compatibility paths for GMT 6.7.0. The caller records the actual implementation."""
from pathlib import Path
import math
import re
import uuid

def option(args, flag, default=None):
    values = [a[2:] for a in args if a.startswith("-"+flag)]
    if len(values)>1:
        raise ValueError("选项重复 -"+flag)
    return values[0] if values else default


def ml_table(args, cwd):
    """Use the 6.7 GSFML tables on builds that lack a working mlconverter."""
    from chron67 import CHRON
    files = [a for a in args if not a.startswith("-")]
    scale, ogr = option(args,"T","g"), option(args,"G")
    if len(files)!=1 or scale not in tuple("cgso") or ogr not in (None,"","s"):
        raise ValueError("请选择一份 GMT/OGR 点文件及年代表 c、g、s 或 o。")
    if any(a.startswith("-") and not re.fullmatch(r"-(?:A|S|Gs?|T[cgso]|V[qewticd]?)",a) for a in args):
        raise ValueError("磁性时转换支持 -A、-G[s]、-S、-T 和 -V。")
    if "-A" in args and ogr is not None:
        raise ValueError("追加文本属性和 OGR 输出只能选一种。")
    ix = "cgso".index(scale)+1
    exact, loose = {}, {}
    key = lambda x: x.upper().replace(".","").replace("-","")
    for item in CHRON:
        exact.setdefault(item[0],item[ix])
        loose.setdefault(key(item[0]),item[0])
    pending = None
    rows, skipped, header = [], 0, []
    for num, line in enumerate((cwd/files[0]).read_text(encoding="utf-8-sig").splitlines(),1):
        s = line.strip()
        if not s or s.startswith(">"):
            continue
        if s.startswith("# @D"):
            if pending is not None:
                raise ValueError(f"第 {num} 行前的磁性时没有坐标。")
            pending = s[4:].split("|")
            if len(pending)!=6 or pending[1].lower() not in ("o","y"):
                raise ValueError(f"第 {num} 行需要六项属性，第二项用 y（年轻端）或 o（年老端）。")
        elif s.startswith("#"):
            if s.startswith(("# @N","# @T")):
                if len(s.split("|"))!=6:
                    raise ValueError("属性表头与六列磁性时属性不匹配。")
                s += "|AnomalyAge" if s.startswith("# @N") else "|double"
            if not rows:
                header.append(s)
        else:
            if pending is None or len(s.split())!=2:
                raise ValueError(f"第 {num} 行需要经度、纬度及对应的 # @D 属性。")
            x,y = map(float,s.split())
            if not math.isfinite(x) or not -90<=y<=90:
                raise ValueError(f"第 {num} 行经纬度无效。")
            name = pending[0]
            if name not in exact and "-S" not in args:
                name = loose.get(key(name),name)
            age = exact.get(name,(-1,-1))[int(pending[1].lower()=="o")]
            skipped += age<0
            value = str(age) if age>=0 else "NaN"
            if ogr is not None:
                if ogr=="s":
                    pending[0] = name
                rows.append("# @D"+"|".join(pending+[value])+"\n"+s)
            else:
                rows.append("\t".join(s.split()+[value]+(pending if "-A" in args else [])))
            pending = None
    if not rows or pending is not None:
        raise ValueError("点表为空，或最后一条属性缺少坐标。")
    if ogr is not None and not all(any(s.startswith(k) for s in header) for k in ("# @N","# @T","# FEATURE_DATA")):
        raise ValueError("OGR 输出需要包含属性名、类型及 FEATURE_DATA 的文件头。")
    return "\n".join((header if ogr is not None else [])+rows)+"\n", "" if option(args,"V") in ("q","e") else f"GSFML 年代表兼容计算（{scale}），{len(rows)} 个点，{skipped} 个未知或缺失年龄记作 NaN。"


def merge(args, cwd):
    """Preserve the base file's segment order, including tracks with no update."""
    def segments(flag):
        path = option(args,flag)
        if not path:
            raise ValueError(f"需要 -{flag} 指定交叉点文件。")
        lines, blocks, current = [], {}, None
        for line in (cwd/path).read_text(encoding="utf-8-sig").splitlines():
            if line.startswith(">"):
                pair = tuple(line[1:].split()[:2])
                if len(pair)!=2 or pair in blocks:
                    raise ValueError("交叉点测线对不完整或重复，无法确定替换范围。")
                current = blocks[pair] = []
            if current is None and line.strip() and not line.startswith("#"):
                raise ValueError("交叉点文件缺少测线对段头。")
            (lines if current is None else current).append(line)
        if not blocks or any(len(b)<2 for b in blocks.values()):
            raise ValueError("交叉点文件缺少数据记录。")
        return lines,blocks
    if any(not a.startswith(("-A","-M","-V")) for a in args):
        raise ValueError("交叉点合并支持 -A、-M 和 -V。")
    lines,base = segments("A")
    other,updates = segments("M")
    if updates.keys()-base.keys():
        raise ValueError("更新文件含原库没有的测线对，请核对两条测线的顺序。")
    for pair, segment in base.items():
        lines.extend(updates.get(pair,segment))
    return "\n".join(lines)+"\n",f"交叉点兼容合并，更新 {len(updates)} 对，保留 {len(base)-len(updates)} 对。"


def two_sites(args,cwd):
    sources = [x for x in args if not x.startswith("-")]
    if len(sources)!=1 or any(x.startswith("-") and not x.startswith(("-G","-I","-R","-V","-r","-L")) for x in args):
        return None
    if option(args,"L","k")!="k" or not option(args,"G"):
        return None
    pts=[]
    for line in (cwd/sources[0]).read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.lstrip()[0] in "#>":
            continue
        x,y=map(float,line.split()[:2])
        if not math.isfinite(x) or not -90<=y<=90:
            raise ValueError("球面站点经纬度无效。")
        if (x,y) not in pts:
            pts.append((x,y))
        if len(pts)>2:
            return None
    if len(pts)!=2:
        return None
    return ["grdmath","-fg"]+[x for x in args if x.startswith(("-R","-I","-r","-V"))]+[
        str(pts[0][0]),str(pts[0][1]),"SDIST",str(pts[1][0]),str(pts[1][1]),"SDIST","MIN","=",option(args,"G")]


def plan(name, args, cwd):
    """Return (actual argv with module, optional internal stdout, explanatory note)."""
    cwd=Path(cwd)
    args=list(map(str,args))
    try:
        if name in ("mlconverter","x2sys_merge"):
            out,note=(ml_table if name=="mlconverter" else merge)(args,cwd)
            return [],out,note
        if name=="sphdistance":
            alt=two_sites(args,cwd)
            if alt:
                return alt,None,"两个站点不能进行球面三角剖分，使用 GMT grdmath 的 SDIST 和 MIN 求最近距离（千米）。"
        if name=="fzblender" and option(args,"S")=="d":
            prefix=option(args,"T","fztrack")
            source=cwd/(prefix+"_analysis.txt")
            if source.is_file():
                # Columns FT/FB are not used by the data-only solution. GMT stops
                # parsing at literal inf, silently dropping columns 26 to 61.
                rows=source.read_text(encoding="utf-8-sig").splitlines()
                changed=0
                for i,line in enumerate(rows):
                    if not line.strip() or line.lstrip()[0] in "#>":
                        continue
                    values=line.split()
                    if len(values)!=61:
                        raise ValueError(f"断裂带分析表第 {i+1} 行应有 61 列。")
                    for j,v in enumerate(values):
                        if math.isinf(float(v)):
                            if j not in (23,24):
                                raise ValueError(f"分析表第 {i+1} 行第 {j+1} 列无穷大。")
                            values[j]="NaN"
                            changed+=1
                    rows[i]="\t".join(values)
                if changed:
                    tmp="fz_"+uuid.uuid4().hex[:10]
                    (cwd/(tmp+"_analysis.txt")).write_text("\n".join(rows)+"\n",encoding="utf8")
                    return [name,*[a for a in args if not a.startswith("-T")],"-T"+tmp],None,"仅使用实测谷底。临时副本中未参与计算的无穷 F 统计量按缺测值读取。"
        if name=="fzanalyzer" and not any(x.startswith("-b") for x in args):
            for i,a in enumerate(args):
                if a.startswith("-") and not a.startswith("-F"):
                    continue
                trace=a.startswith("-F")
                src=cwd/(a[2:] if trace else a)
                if not src.is_file():
                    continue
                rows=src.read_text(encoding="utf-8-sig").splitlines()
                n=61 if trace else 9
                for k,s in enumerate(rows):
                    if not s.strip() or s.lstrip()[0] in "#>":
                        continue
                    values=s.split()
                    if len(values)<7:
                        raise ValueError(f"{src.name} 第 {k+1} 行少于 7 列。")
                    rows[k]="\t".join(values+["0"]*(n-len(values)))
                new="fz_"+uuid.uuid4().hex[:10]+".txt"
                (cwd/new).write_text("\n".join(rows)+"\n",encoding="utf8")
                args[i]=("-F" if trace else "")+new
            return [name,*args],None,"在副本中预留模型输出列，保留原始观测。"
        return [name,*args],None,""
    except (ValueError,OSError) as exc:
        raise RuntimeError(str(exc)) from exc


def finish(name,args,cmd,cwd,code):
    if name!="fzblender" or not cmd:
        return
    tmp,original=option(cmd,"T"),option(args,"T","fztrack")
    if tmp and tmp!=original:
        root=Path(cwd)
        for path in root.glob(tmp+"_*"):
            if path.name==tmp+"_analysis.txt":
                path.unlink()
            elif code==0:
                path.replace(root/(original+path.name[len(tmp):]))

if __name__=="__main__":
    import sys,subprocess
    module,*args=sys.argv[1:]
    actual,out,note=plan(module,args,Path.cwd())
    if note:
        print(note,file=sys.stderr)
    if out is not None:
        sys.stdout.write(out)
    else:
        code=subprocess.call(["gmt",*actual])
        finish(module,args,actual,Path.cwd(),code)
        sys.exit(code)
