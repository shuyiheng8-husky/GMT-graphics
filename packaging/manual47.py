"""从桌面帮助数据生成离线手册。可选 --print 生成 PDF 和 DOCX。"""
from pathlib import Path
from html import escape as esc
import sys, subprocess, shutil

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
import gmt_semantics as sem
docs = root / "docs"
docs.mkdir(exist_ok=True)
from param_guide import MAGNETIC
data = sem.help_data().copy()
data["params"]={**data["params"],**MAGNETIC}
style = """<meta charset=utf-8><style>
body{font:16px/1.65 'Noto Sans CJK SC','Microsoft YaHei',sans-serif;max-width:950px;margin:4% auto;padding:0 4%;color:#203945;overflow-wrap:anywhere}
h1,h2{color:#11455a;line-height:1.35}h2{border-top:3px solid #147d80;padding-top:14px}a,b,h3{color:#086b70}h3{margin-bottom:4px}code{white-space:pre-wrap;color:#17415f}small{color:#536a72}
nav{columns:3}nav a{display:block}p{margin:.45em 0}article{border-left:3px solid #b4dede;padding-left:12px;margin-bottom:20px}
@page{size:A4;margin:18mm 17mm 21mm} @media print{body{margin:0;padding:0;font-size:10pt}h2,h3{break-after:avoid}article{break-inside:avoid}nav{font-size:8pt}input{display:none}}
</style>"""
intro="""<h1>GMT 绘图工作台 4.7</h1>
<p>用户手册　｜　参数面板修订版　·　GMT 6.7.0</p>
<p>示例使用随项目分发的数据。目录列出可选模块，实际验证范围请查 verification 中的逐项记录。请用 windows.json 核对 EXE 的版本和测试结果。</p>
<h2>01　打开工作台与第一幅地形图</h2>
<p>源码环境需 Python、PyQt5 和 Pillow。Windows 便携包完整解压后双击 GMT绘图工具.exe。源码版安装 Python 依赖后运行 start_gui.bat。保持 gmt、static、sample、examples 与两个 JSON 文件的相对位置。左下角若显示未找到 GMT，可编辑工程，无法计算。</p>
<p>从帮助菜单选择“示例工程”，打开 A_西太平洋。选中 grdcut，依次核对西、东、南、北四个框为 148、162、14、26。输入 sample_grid_wpac.grd 以度表示坐标，间距 10 弧分。区域宽 14°，网格线配准包括两端，因此应有 14×6+1=85 列、73 行。</p>
<p>点全图预览。检查图窗中的海岸线、深海区和色标，再回到 makecpt 更改颜色，重新预览。两次预览都应标为 120 dpi。水深的负值越小，海底越深。若极值偏离 −7558 至 −1363 m，先查数据源和四界，暂停导出。</p>
<h2>02　从空白画布连线</h2>
<p>在左栏搜索命令，拖入中间画布。将 grdcut 的网格输出分别拖到 grdimage 主网格和 grdgradient 输入，再把梯度输出接到阴影端口。把 makecpt 的输出分别接到成像与色标条。按 grdimage、coast、colorbar 顺序连接图层。数据线负责传值，图层线决定绘制先后。</p>
<p>在右栏修改参数。右击名称或输入框读说明，用 F1 查看当前项。常用页填四界时不加 -R。查找框区分 -T 和 -t。值框只填选项后的内容，点浅蓝色按钮套用示例，点清除停用。按钮提供试绘起点，实际数值应按输入单位和图幅选取。切换标签前保存自己的工程副本。改接时按 Esc 取消，用 Ctrl+Z 撤销。</p>
<p>投影控制显示坐标。兰勃特正形圆锥依次填中央经线 155、原点纬度 20、标准纬线 15 和 25、图宽 15 cm。代码预览应显示 <code>-JL155/20/15/25/15c</code>。写入坐标系信息不等于重新投影网格。</p>
<h2>震源机制平面图与剖面图</h2>
<p>从文件菜单打开 examples/meca.gmtflow.json。示例是三条模拟记录，不能用于地震目录分析。按七列读取经度、纬度、深度（km）、走向、倾角、滑动角和震级。选中 meca 后搜索 -S，七列等大对应 a0.6c+m。去掉 +m 才会随震级缩放。</p>
<p>在 -T 选择双节面或单个节面。清除后恢复普通填色。单个节面不能据此认定为真实破裂面。-W 控制默认画笔，-L 设轮廓。小写 -t 设整层透明度，填 20 表示 20% 透明。-X 与 -Y 只移动纸面原点，叠图时通常留空。</p>
<p>打开 examples/depth.gmtflow.json。上游 makecpt 的 12/35/9+n 把 12 到 35 km 分为 8 档。meca 会按有效深度范围重采样，改动 -D 或输入文件后可点击“按事件深度更新上游色带”。这一操作会改变共用该色带的下游图层。如已做读列变换，请根据变换后的深度手动设置。色标上的单位应与目录一致。</p>
<p>打开 examples/coupe.gmtflow.json。测线两端为 112.5°E、30°N 和 115.5°E、30°N。剖面两侧各取 30 km。横轴表示沿线距离，纵轴向下为正深度，单位均为 km。这里 -A 设测线，-D 调整符号位置，与 meca 不同。</p>
<h2>03　沿测线采样与散点成网格</h2>
<p>打开 B_测线采样。project 以 150/20 为起点，160/25 为终点，-G10 -Q 表示按 10 km 采样。把点表接到 grdtrack，选择示例网格。结果应为 118 行，末段约 7.503 km。首两列是经纬度，第三列为里程，第四列为采样值。两张网格的排列决定附加列顺序。</p>
<p>打开 C_散点成网格。文本表每行依次写经度、纬度、数值，用空白分隔。让 blockmedian 与 surface 使用相同四界和 10m 间距。这里 m 表示弧分。grdcontour 的 1000 沿用高程单位米。加密网格不能补足原始测点，解释前应核对空白区与控制点。</p>
<h2>磁性时、断裂带和航次数据</h2>
<p>使用 mlconverter 读取 sample/chrons.gmt。每个点前的 # @D 属性给出编号、年轻端 y 或年老端 o、板块、文献、标识和来源。选 -Tc 后，两条模拟记录的年老端年龄为 0.78 和 1.95 Ma。切换年代表会改变结果。未知年龄为 NaN，不可替换为零。</p>
<p>Windows 捆绑的 GMT 未导出 mlconverter。程序使用 6.7.0 的四套年代表换算。x2sys_merge 按测线对和段号合并。mgd77manage 的 -Aa 兼容路径只适用于数值型新增列，选择一个 .nc 航次文件，按记录顺序每行一个有限数，-I 用短名/名称/单位/d/1/0/说明。请先保留原始航次文件。</p>
<p>仅有两站的 sphdistance 千米距离网格由 GMT grdmath 的 SDIST 和 MIN 计算。fzblender 的 -Sd 在没有实测谷宽或振幅时不能估算质量权重。程序用 filter1d 沿里程平滑单段中心线，宽度、权重和两翼仍记为 NaN。跨缺口的结果不能当作新增观测。</p>
<h2>04　导出与排错</h2>
<p>正式运行后在图窗选择目标图签，核对图名、范围和分辨率，再分别保存 PNG 和 PDF。固定图宽时，300 dpi 的像素宽度约为 150 dpi 的两倍。PDF 应从原件另存，检查放大后的线条、中文和页数。</p>
<p>代码预览可复制 Bash 命令。保存脚本时会为识别到的外部输入创建 inputs_ 开头的目录。移动时把目录与脚本一起复制。新环境需 Bash、GMT 6.7.0 和相应字体。包含兼容计算的脚本还需要 Python 3 及随脚本导出的文件，航次新增列需 NetCDF 运行库。运行后检查 job 中间结果。中文字体需要正确的 Ghostscript 映射，图面乱码时不要以文件存在作为成功依据。</p>
<p>出现缺输入提示时，先检查节点的文件或上游来源，再看连线类型。网格错位时依次检查经纬顺序、配准、步长和 CRS。跨日期变更线可用连续经度 176/190/2/13。运行失败后先检查日志中的首个错误，确认重新运行生成的文件时间。</p>"""
names=sorted(data["modules"])
nav='<nav>'+''.join(f'<a href="#m-{n}">{n}　{esc(data["modules"][n]["cn"])}</a>' for n in names)+'</nav>'
def chapter(n,full):
    m=data["modules"][n]
    packet=sem.help_packet(n)
    txt=f'<section><h2 id="m-{n}">{n}　{esc(m["cn"])}</h2><p>{esc(m["brief"])}</p>'
    txt+=f'<p>输入　{esc("、".join(packet["inputs"]))}　输出　{esc("、".join(packet["outputs"]))}</p>'

    for group in ("positionals","params"):
        for key,e in data[group].items():
            if not key.startswith(n+":") or key in data["skipped"]:continue
            flag=key.split(":",1)[1]
            label=("位置参数 " if group=="positionals" else "-")+flag
            if not full:
                txt+=f'<p><b>{esc(label)}</b>　{esc(e["zh"])}</p>'
                continue
            txt+=f'<article><h3>{esc(label)}　{esc(e.get("syntax",""))}</h3>'
            for k,title in zip(("zh","fill","unit","range","unset","depends","example","errors","orig"),("作用","填写","单位","范围","未设置","依赖","示例","常见错误","GMT 6.7 原文")):
                if e.get(k):txt+=f'<p><b>{title}</b>　{esc(str(e[k]))}</p>'
            txt+='</article>'
    return txt+'</section>'
overview=intro+'<h2>05　命令速查</h2><p>可用 Ctrl+F 查中文、命令和参数。各参数的完整字段见同目录的模块与参数索引。部分示例含语法占位符，需替换为实际文件和数值。</p>'+nav
body=overview+''.join(chapter(n,False) for n in names)
(docs/'用户手册.html').write_text(style+'<title>GMT 用户手册</title><a href="模块与参数索引.html">打开完整参数索引</a>'+body,encoding='utf8')
(docs/'模块与参数索引.html').write_text(style+'<title>GMT 参数索引</title><a href="用户手册.html">返回用户手册</a><h1>模块与参数索引</h1><p>按 Ctrl+F 搜索。下列目录项不作为独立选项发送。'+esc('、'.join(data['skipped']))+'</p>'+nav+''.join(chapter(n,True) for n in names),encoding='utf8')
if '--print' in sys.argv:
    subprocess.run(['pandoc','-f','html','--toc','--toc-depth=2','-o',str(docs/'用户手册.docx')],input=body.encode(),check=True)
    from reportlab.platypus import SimpleDocTemplate,Paragraph,PageBreak
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.lib.pagesizes import A4
    import re
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    class Manual(SimpleDocTemplate):
        def afterFlowable(self, flow):
            if hasattr(flow,"mark"):
                self.canv.bookmarkPage(flow.mark)
                self.canv.addOutlineEntry(flow.getPlainText(),flow.mark)
    def footer(canvas,doc):
        canvas.setFont("Helvetica",9)
        canvas.setFillColorRGB(.14,.36,.42)
        canvas.drawString(46,31,"GMT   /   4.7                                     "+str(doc.page))
    pdf=Manual(str(docs/'用户手册.pdf'),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=40,bottomMargin=48,title='GMT 绘图工作台 4.7')
    story=[]
    for i,(tag,t) in enumerate(re.findall(r'<(h1|h2|p)[^>]*>(.*?)</\1>', body, re.S)):
        heading=tag!="p"
        sty=ParagraphStyle(tag,fontName='STSong-Light',wordWrap='CJK',fontSize=16 if heading else 10.5,
              textColor='#066962' if heading else '#19354a',leading=24 if heading else 16,keepWithNext=heading,spaceBefore=10 if heading else 0,spaceAfter=5)
        para=Paragraph(t.replace('<b>','<font color="#086b70">').replace('</b>','</font>'),sty)
        if heading:para.mark="s"+str(i)
        story.append(para)
    pdf.build(story,onFirstPage=footer,onLaterPages=footer)
