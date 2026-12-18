"""GMT 6.7.0 选项说明与可选起始值。只按模块或匹配到的原始语义套用。"""
import re


def enrich(params):
    def guide(entry, title, effect, hint, picks, fill, unit, limits, unset, link, caution, **extra):
        entry.update(title=title, zh=effect, hint=hint, picks=picks, fill=fill,
                     unit=unit, range=limits, unset=unset, depends=link, errors=caution, **extra)
        entry["example"] = "  /  ".join(f"{label}  -{flag}{value}" for label, value in picks) or f"-{flag}"

    for key, e in params.items():
        module, flag = key.split(":", 1)
        orig = e["orig"]
        plot_shift = params.get(module + ":X", {}).get("orig", "").startswith("Shift origin")
        if flag in ("X", "Y") and (plot_shift or module == "subplot"):
            axis, pos, neg, dim = ("水平", "右", "左", "x") if flag == "X" else ("垂直", "上", "下", "y")
            guide(e, axis+"移动图层", f"正值向{pos}，负值向{neg}。移动图纸上的绘图原点，数据坐标不变。",
                  "纸面距离，如 0.5c", [(f"向{pos} 5 mm", "0.5c"), (f"向{neg} 5 mm", "-0.5c")],
                  f"填带正负号的距离。0.5c 向{pos}移半厘米，a0.5c 只临时移动本次绘图。默认 r 为相对移动，后续图层沿用新原点。",
                  "c 为厘米，i 为英寸，p 为磅。省略单位时按 PROJ_LENGTH_UNIT。",
                  "可正、可负。现代模式使用 r 或 a，需保证内容落在页面内。",
                  "叠加同一底图时通常省略，沿用当前绘图原点。",
                  "与另一轴的偏移可独立使用。绘制同一地区的多层数据时保持原点一致。",
                  "图层错位时先检查偏移量。经纬度范围要在 -R 中修改。",
                  syntax=f"-{flag}[a|r]<{dim}shift>",
                  orig=params["meca:X"]["orig"], check="shift")
        elif flag == "c" and orig.startswith("Move to next subplot"):
            guide(e,"子图位置","在多面板图中切换绘图区。行、列从 0 开始计数。","行,列 或面板序号",
                  [("下一幅",""),("左上","0,0"),("首行第 2 幅","0,1")],
                  "选“下一幅”只写 -c，或填行号,列号。例如 1,0 为第二行第一列。也可直接填面板序号。",
                  "无单位","非负整数，不能超出已创建的行列数。","不主动切换面板，继续使用当前面板。",
                  "只在 subplot begin 与 subplot end 之间使用。","往同一幅图叠加多个图层时不要逐层切换面板。",check="panel")
        elif flag == "p" and orig.startswith("Select a 3-D pseudo"):
            guide(e,"观察方向","仰角越低，画面越倾斜。单填一个角度只会平面旋转。","方位角/仰角",
                  [("西北斜视","315/35"),("俯视","180/90")],
                  "从正北顺时针量方位角，仰角从水平面向上量。315/35 从西北方向以 35° 仰角观察。可追加 /底面高度。",
                  "角度用度，底面高度与 z 数据同单位。","常用方位角 0–360°，仰角大于 0° 且不超过 90°。",
                  "常规二维视图，不施加透视变换。","三维底面高度配合 -Jz 或 -JZ。+w 指定固定数据点，+v 指定固定纸面位置。",
                  "底图与叠加层应保持相同视角。倾斜显示不会生成高程数据。")
        elif flag == "t" and orig.startswith("Set layer transparency"):
            guide(e,"图层透明度","0 完全不透明，100 完全透明。提高数值可透出下方底图。","透明度 0–100，不加 %",
                  [("微透","20"),("半透明","50"),("仅填充","40+f")],
                  "填 20 表示透明 20%，保留 80% 不透明度。40/0 让填充透明 40%，描边保持不透明。+f 只调填充，+s 只调描边。",
                  "百分数，直接填写数字。","每项均为 0 到 100，包含端点。",
                  "默认 0，图层不透明。","透明效果在 PDF 或经支持透明度的转换器导出的位图中查看。按记录读透明度仅适用于支持此功能的符号模块。",
                  "不要把透明度误作不透明度。100 会让整层看不见。",check="opacity")
        elif flag == "U" and orig.startswith("Plot GMT Unix"):
            guide(e,"出图时间戳","在图旁标记生成时间，可附加版本标签。正式制图时可关闭。","标签或位置修饰符",
                  [("显示时间",""),("加草稿标记","Draft")],
                  "选“显示时间”只写 -U。可填标签，+jBL 以左下为参考，+o 设置偏移，+t 用自定义文本替代时间。",
                  "偏移可用 c（厘米）、i（英寸）或 p（磅）。","常用参考点为 BL、BR、TL、TR。","不绘制时间戳。",
                  "+c 把当前命令作为标签，可能很长。","这是制图时间，不能代替发震时间或观测时间。")
        elif flag == "V" and (orig.startswith("Change the verbosity") or module=="gmtpmodeler"):
            guide(e,"运行日志","控制运行时显示的消息。排查读表或投影问题时可打开详细信息。","日志级别",
                  [("警告","w"),("详细信息","i"),("调试","d")],
                  "填 q 静默、e 只报错、w 警告、t 计时、i 信息、c 兼容提示或 d 调试。",
                  "无单位","选择一个小写字母。","使用 GMT_VERBOSE，通常为 w。",
                  "只改变运行日志的详细程度。","静默会隐藏诊断信息。首次运行建议保留警告。")
        elif flag=="B" and (orig.startswith("Frame settings") or module=="events"):
            guide(e,"坐标轴与网格","选择刻度、标注和网格线。叠图时通常只画一次边框。","如 af 或 afg",
                  [("自动刻度","af"),("加网格","afg")],
                  "a 为标注间隔，f 为短刻度，g 为网格。a2f1g2 每 2 个单位标注并画网格，每 1 个单位画短刻度。",
                  "与坐标轴一致，经纬度常用度。","间隔应为正数，省略数值时自动选择。",
                  "本层不额外请求坐标标注，已有底图的边框保留。","范围和投影会影响刻度的疏密。",
                  "多个图层反复画坐标轴会使线条变粗。")
        elif flag=="h" and orig.startswith("Input/output file"):
            guide(e,"表头行数","跳过开头的字段名或单位行，避免把它们读成观测值。","如 i1 跳过一行",
                  [("跳过 1 行","i1"),("跳过 2 行","i2")],
                  "i 后填输入表头行数，o 指定输出表头。输入首行为经度、纬度等字段名时填 i1。",
                  "行","非负整数。","通常直接读取数据，取决于 GMT 的表头设置。",
                  "文本表应按行数填写。二进制输入中的表头长度按字节处理。","首行已经是数据时不要选 i1，否则会丢掉首条记录。")
        elif flag=="i" and orig.startswith("Set alternate input"):
            guide(e,"输入列顺序","按指定顺序读列，列号从 0 开始。没有列出的数值列会被舍弃。","列号用英文逗号分隔",
                  [("交换前两列并保留其余 5 列","1,0,2:6")] if module=="meca" else [],
                  "0,1,2 只取前三列。1,0,2:6 对调前两列，并保留第 3 至第 7 列。+s 乘比例，+o 加偏移。",
                  "列号无单位，换算后要核对数据单位。","从 0 至最后一列编号。","按文件原顺序读入。",
                  "所选列须满足本模块的输入格式。","只写 1,0 会丢失深度、震级等后续数值。")
        elif flag=="d" and orig.startswith(("+c Append first column","On (i)nput")):
            guide(e,"缺测值标记","把文件约定的缺测码转换为 NaN，避免极端假值影响计算。","如 i-9999",
                  [],"若数据说明明确用 -9999 表示缺测，填 i-9999。+c2 表示从编号 2 的列开始处理。",
                  "同原始数据。","缺测码须与文件记录相符。","不额外替换指定的缺测码。",
                  "请按数据字典选择，不能根据最小值猜测。","负高程和负异常可能是真实观测值。")
        elif flag=="e" and orig.startswith("Only accept input data"):
            guide(e,"按文本筛选","只读包含指定文字的记录。加 ~ 可排除匹配行。","匹配文字或 /正则表达式/",
                  [],"填 EQ01 保留含 EQ01 的行，~EQ01 排除这些行，/EQ01/i 忽略大小写。",
                  "无单位","字符串或有效的正则表达式。","不按文字筛选。",
                  "用于包含文本的输入记录。","匹配作用于整条记录，EQ01 也可能命中 EQ010。")
        elif flag=="q" and orig.startswith(("Select input rows","Select input (-q")):
            guide(e,"输入行范围","只处理指定的记录，便于先用少量数据检查绘图。","如 i0:9",
                  [("前 10 条","i0:9")],"i0:9 读取编号 0 到 9 的记录。i~0:9 排除这些记录。+c 后加列号可按该列数值区间筛选。",
                  "按行筛选无单位，按列筛选沿用该列单位。","记录号从 0 开始，包含区间端点。",
                  "不按行号筛选。","多段数据可用 +s 每段重新计数。","正式导出前清除试绘用的行数限制。")
        elif module in ("meca", "coupe"):
            cross = module == "coupe"
            if flag=="T":
                suffix = "+p0.5p,black"
                guide(e,"节面显示","只画所选节面和外圆，不填象限。绘制矩张量时，节面叠加在张量图上。",
                      "0 双节面，1 或 2 单节面", [("双节面","0"),("节面 1","1"),("节面 2","2")],
                      f"填 0 同时显示两个节面。填 1 或 2 只画指定节面。单独设笔可填 0{suffix}，兼容旧写法 0/0.5p,black。",
                      "节面编号无单位，线宽 p 为磅。","节面编号只能是 0、1、2。",
                      "不启用时按正常方式画震源球。"+"单写 -T 则显示两个节面。",
                      "默认沿用 -W 的画笔。整层透明度由小写 -t 设置。",
                      "仅凭双力偶解无法判定哪个节面是真实断层面。没有独立约束时建议保留两个节面。",
                      check="mecaT", syntax="-T[<plane>][+p<pen>]")
            elif flag=="W":
                guide(e,"默认画笔","控制线宽、颜色和线型。符号密集时可用细线，放大单个机制解时可适当加粗。",
                      "线宽,颜色,线型",[("细线","0.25p,black"),("标准","0.5p,black"),("加粗","0.8p,black")],
                      "0.5p,black 为黑色实线。0.5p,gray40,- 为灰色虚线。需要保留默认线宽时可直接填颜色名。",
                      "p 为磅，1 磅约 0.353 毫米。","线宽非负。RGB 分量取 0–255。",
                      "使用 GMT 默认线宽和黑色。","-L 可以单设轮廓，-T 可单设节面笔。",
                      "过粗的线会遮盖小震源球内部细节。请按最终印刷尺寸核对。")
            elif flag=="S":
                guide(e,"机制解格式与尺寸","按输入表选择格式。走向、倾角、滑动角和震级组成的七列数据用 a。",
                      "格式与尺寸，如 a0.6c",[("七列","a0.6c"),("七列等大","a0.6c+m"),("GCMT","c0.6c")],
                      "a 的列顺序为 X、Y、深度、走向、倾角、滑动角、震级。例如 114 30 12 210 45 90 5.2。c 需要两组走向、倾角、滑动角，以及地震矩的尾数和指数（dyn·cm）。m、d、z 依次使用完整张量、最佳双力偶和偏张量，列为 X Y 深度 mrr mtt mff mrt mrf mtf 指数。x、y、t 使用主轴数据，p 使用两组走向和一个倾角等信息。",
                      "地理位置用度，深度通常用 km，角度用度。c 作尺寸后缀表示厘米。",
                      "a、c、d、m、p、t、x、y、z。倾角通常为 0–90°。",
                      "必须指定格式。省略尺寸时从必需列后的下一数值列读取。",
                      "a0.6c 以震级 5 为尺寸基准。+m 统一大小，+s 改参考震级，+l 按地震矩线性缩放。"+("剖面由 -A 定义。" if cross else "用 -A 移位时要核对后续坐标列。"),
                      "不能把矩张量分量直接按七列格式读取。同一组数据若用 +m，球的大小就不再表示震级。")
            elif flag=="A" and cross:
                guide(e,"剖面位置与宽度","给定测线后把附近的事件投影到剖面。带宽越大，纳入的远处事件越多。",
                      "如 a112/30/114/30+w10",[],
                      "a 后填起止经纬度，b 后填起点经纬度、走向和长度。c、d 用于笛卡尔坐标。+w10 取两侧各 10 km，+d 调整剖面倾角。",
                      "经纬度与倾角用度，长度、半宽和深度用 km。","起终点不能重合，半宽为正数。",
                      "必须定义剖面。默认垂直于水平面，未设半宽时不限制带宽。",
                      "+r 可从剖面推算范围，+z 调整深度范围，+c 只输出范围。",
                      "不要将走向与测线终点混填。深度向下增加时核对纵轴方向。")
            elif (flag=="A" and not cross) or (flag=="D" and cross):
                guide(e,"错开重叠符号","移动震源球并画引线，原始事件位置保持不变。",
                      "引线样式或偏移",[("读取新位置",""),("标出原点","+s0.08c")],
                      "在必需数据后、事件名之前提供两个新位置数值。+p 设置引线，+s 标出原位置，+g 设置标记填色。"+("新位置为剖面距离与深度，+c 表示提供经纬度。" if cross else "可用 +o0.4c/0.2c 指定纸面偏移。"),
                      "新位置沿用对应坐标单位，纸面偏移可用厘米。","位置必须落在可见绘图区内。",
                      "在原位置绘制。","先确认 -S 的数据格式和附加列。","记录中的标签不能代替两个数值坐标。")
            elif flag=="D":
                guide(e,"震源深度筛选","只绘制指定深度区间内的事件，原始目录保持不变。",
                      "最浅/最深，如 0/30",[("0–30 km","0/30"),("0–70 km","0/70")],
                      "目录第三列为千米时，填 0/30 可查看 0 到 30 km 的事件。",
                      "与第三列一致，示例按 km。","下限不大于上限。","不按深度筛选。",
                      "范围过滤作用于深度列，与 -C 的颜色范围不同。","若深度以米记录，30 km 应写成 30000。")
            elif flag=="C":
                guide(e,"按深度着色","用第三列震源深度查色带，为压缩象限着色。",
                      "深度色带文件",[],"连接上游 makecpt 输出，或选择按目录深度范围生成的 CPT 文件。",
                      "色带数值与第三列深度单位一致。","覆盖要区分的深度范围。","没有当前色带时按 -G 填色。",
                      "图中绘制色标时连接同一份 CPT。" if cross else "GMT 6.7.0 的 meca 会按深度筛选后的最小值和最大值重采样色带。让 makecpt 按实际深度上下界等分，再把同一份 CPT 连接到 colorbar。",
                      "地形高程与震源深度的正负方向可能相反。" if cross else "改变 -D 或更换目录后需重新核对色标。若 CPT 为 0–40 而事件仅有 12–35，直接显示原色标会误导读者。",
                      orig="Use CPT to assign colors based on depth-value in 3rd column.",syntax="-C<cpt>")
            elif flag in ("E","G"):
                comp=flag=="G"
                color="黑色" if comp else "白色"
                guide(e,("压缩" if comp else "膨胀")+"象限填色",
                      "调整压缩象限的颜色，与浅色膨胀象限区分。" if comp else "调整膨胀象限的颜色，与深色压缩象限区分。",
                      "颜色名或 R/G/B", [("黑色","black"),("深蓝","24/61/94")] if comp else [("白色","white"),("浅灰","235/235/235")],
                      "填颜色名、灰度值、R/G/B 或十六进制色值。","通道值无单位。","RGB 各分量 0–255。","默认"+color+"。",
                      "与另一象限保持明度对比。-C 可以按深度为压缩象限着色。","使用 -T 只画节面时普通双力偶不显示象限填色。")
            elif flag=="L":
                guide(e,"震源球轮廓","勾勒符号轮廓，浅色象限在浅色背景上也能辨认。","线宽,颜色",
                      [("细黑线","0.25p,black"),("黑色","0.5p,black")],"填 0.25p,black 加细黑色轮廓。","p 为磅。","线宽非负。",
                      "不额外指定轮廓画笔。","可覆盖 -W 的默认轮廓样式。","符号很小时过粗的描边会遮盖象限。")
            elif flag=="N" or (flag=="Q" and cross):
                border=flag=="N"
                guide(e,"允许越过图框" if border else "关闭剖面文件输出",
                      "保留图框外的符号，边缘处的震源球可能伸到页边。" if border else "只绘制剖面，不另存剖面信息文件。",
                      "",[("启用","")],"勾选启用，取消勾选恢复默认行为。","无单位。","开或关。",
                      "忽略图框外的符号。" if border else "按模块默认行为输出剖面信息。",
                      "范围仍由 -R 控制。" if border else "不改变输入的地震目录。","检查页边是否遮挡标注。" if border else "需要后续处理剖面文件时不要启用。",toggle=True)
            elif flag in ("H","I"):
                scale=flag=="H"
                guide(e,"整体缩放" if scale else "压缩象限明暗",
                      "同时缩放符号和线宽，便于适配版面。" if scale else "正值提亮、负值压暗压缩象限，不改变震源数据。",
                      "比例系数" if scale else "强度值",[("缩小","0.8"),("放大","1.2")] if scale else [("提亮","0.2"),("压暗","-0.2")],
                      "填固定数值。只写开关时需要从输入表读取相应附加列。","无量纲。","用正数，1 为原始大小。" if scale else "通常取 −1 到 1。",
                      "不额外缩放。" if scale else "不改变明暗。","-S 控制基本尺寸。" if scale else "配合 -C 或 -G。",
                      "各图层比较震级时保持相同尺度。" if scale else "明暗变化可能影响深度与颜色的对应关系。")
            elif flag=="F":
                guide(e,"主轴与标签","标出 P、T 轴的位置，或调整轴符号和标签背景。","指令和样式，如 a0.12c",
                      [("显示主轴","a0.12c")],"a 后接主轴符号尺寸。e、g 分别指定 T、P 轴填色，p、t 指定 P、T 轴轮廓，r 增加标签背景。",
                      "符号大小 c 为厘米，画笔 p 为磅。","尺寸为正值。","不额外绘制主轴标记。",
                      "轴标记用 -Fa 启用。","P、T 轴是机制解主轴，不能直接当作区域主应力方向。")
        elif key=="coast:D":
            guide(e,"海岸线分辨率","精度越高，小岛和岬角细节越多，绘制也越慢。","分辨率代码",
                  [("自动","a"),("区域图","i"),("局部细节","h")],
                  "a 按区域自动选择，c、l、i、h、f 对应从粗略到完整的五档岸线。+f 允许缺少所选数据库时退到低一级。",
                  "无单位。","选择一个小写字母。","现代模式自动选取，经典模式为 l。",
                  "-A 还能按面积筛除小岛。","全球图用完整分辨率可能明显变慢。")
        elif key=="gmtmath:T":
            guide(e,"自变量序列","为表达式提供 T 的采样位置。间隔越小，输出记录通常越多。","起点/终点/间隔",
                  [("0 至 10","0/10/1")],"填 0/10/1 生成 0 到 10 的整数序列，也可给出数列文件或逗号分隔的数值。",
                  "由自变量的含义决定。","等距序列的间隔不能为零。","有输入表时可从表列读取自变量。",
                  "配合逆波兰表达式中的 T 使用。","此处设置自变量，不控制色带。")
        elif flag=="x" and "OpenMP" in e["zh"]:
            guide(e,"并行线程数","限制本次计算使用的线程数，为其他程序保留处理能力。","线程数",
                  [("单线程","1"),("四线程","4")],"填正整数限制线程数。负数表示从可用线程数中扣除相应数量。",
                  "个","取值受机器和运行库限制。","沿用 GMT 构建和运行环境的线程设置。",
                  "仅对支持 OpenMP 的构建和并行计算步骤生效。","线程数越多并不一定越快。",orig="Limit the number of cores used in multi-threaded algorithms (OpenMP required).")
        if key in START:
            e["title"],e["hint"],e["picks"]=START[key]
        if key=="meca:d":
            e.update(orig="Replace any <nodata> values in input data with NaN. +c Append first column to be affected [2].",syntax="-di<nodata>[+c<col>]")
        if key in ("meca:B","coupe:B"):
            e["required"]=False
        if e.get("title") and flag in ("B","U","V","p","t","c","X","Y"):
            e["syntax"] = e["syntax"].split(" Specify ")[0]
        if not e.get("title"):
            zh=e["zh"].strip()
            parts=re.split(r"[：。；，]",zh,maxsplit=1)
            if len(parts[0])<=13 and len(parts)>1 and len(parts[1])>5:
                e["title"]=parts[0]
                e["summary"]=parts[1].split("。")[0]+"。"
            else:
                e["summary"]=zh.split("。")[0]+"。"
        if re.match(r"^-[a-zA-Z] [A-Z][a-z]",e["syntax"]) and e["syntax"][3:].startswith(("Do not ","Do Not ","Force ","Suppress ","Print ","Report ","Only ")):
            e["syntax"]="-"+flag
            e["toggle"]=True


START={
    "colorbar:D":("色标位置与尺寸","参考点、长度、宽度与偏移",[("下方水平","JBC+w12c/0.35c+o0/0.7c+h"),("右侧垂直","JRM+w8c/0.35c+o0.55c/0")]),
    "plot:S":("符号形状与大小","如 c0.15c",[("圆点","c0.15c"),("三角","t0.2c"),("星形","a0.3c")]),
    "plot:G":("符号或多边形填色","颜色名或 R/G/B",[("蓝色","32/99/155"),("橙红","210/80/44")]),
    "plot:W":("线宽与线型","线宽,颜色,线型",[("细线","0.25p,black"),("实线","0.5p,black"),("虚线","0.5p,black,-")]),
    "coast:W":("海岸线画笔","线宽,颜色",[("细线","0.25p,black"),("标准","0.5p,black")]),
    "coast:G":("陆地填色","颜色名或 R/G/B",[("浅灰","gray90"),("米色","244/240/226")]),
    "coast:S":("水域填色","颜色名或 R/G/B",[("淡蓝","216/236/245"),("白色","white")]),
    "coast:C":("湖泊填色","颜色名或 R/G/B",[("淡蓝","216/236/245"),("白色","white")]),
    "surface:T":("曲面张力","0–1，先比较不同张力的剖面",[("最小曲率","0"),("试算","0.35"),("调和","1")]),
    "surface:I":("输出网格间距","按测点间隔与坐标单位填写",[]),
    "grdgradient:A":("光照方位角","从正北顺时针量取，单位为度",[("西北","315"),("东北","45")]),
    "grdgradient:N":("梯度归一化","如 t0.6",[("柔和","t0.6"),("较强","t1")]),
    "grdimage:I":("地形光照","强度网格路径或 +d",[("自动计算","+d")]),
    "grdimage:Q":("缺测区透明","可指定透明色",[("透明 NaN","")]),
    "grdimage:E":("投影栅格分辨率","单位 dpi",[("预览","150"),("印刷试样","300")]),
    "grdcontour:C":("等值线间距","与网格 z 同单位",[("每 100","100"),("每 500","500")]),
    "grdcontour:A":("等值线标注间隔","按 z 单位填写，n 关闭标注",[("关闭","n"),("每 500","500")]),
    "grdcontour:W":("等值线画笔","线宽,颜色",[("细线","0.25p,gray40"),("黑色","0.5p,black")]),
    "makecpt:T":("色带范围与步长","最小值/最大值/步长",[("海底高程示例","-8000/0/500"),("对称示例","-50/50/5")]),
    "project:G":("测线采样间距","与距离单位一致，地理距离需核对 -Q",[]),
}


def problem(entry,value):
    rule=entry.get("check")
    if rule=="opacity" and value:
        parts=re.sub(r"(?:\+[fs])+$","",value).split("/")
        if parts!=[""] and (len(parts)>2 or any(not re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)",s) or float(s)>100 for s in parts)):
            return "透明度应为 0–100，示例 20 或 40/0。"
    if rule=="panel" and value and not re.fullmatch(r"\d+(?:,\d+)?",value):
        return "请输入非负序号或行,列，例如 0,1。"
    if rule=="mecaT" and value and not re.fullmatch(r"[012]?(?:(?:\+p|/).+)?",value):
        return "节面选 0、1 或 2。画笔写法如 0+p0.5p,black。"
    if rule=="shift" and value and re.search(r"^-[XY]|[°%]$",value):
        return "只填纸面距离，例如 0.5c，不要附加选项名或角度。"
    return ""

# Windows 6.7.0 omitted the mlconverter entry point, so --help yields no schema.
def magnetic_fields():
    result={}
    for flag,title,effect,hint,picks,unset,caution,syntax in [
        ("T","磁极性年代表","同一磁性时的年龄随标尺变化。用于年代对比时，全图应采用同一套标尺。","选择一个字母",
         [("CK 1995","c"),("Gee & Kent 2007","g"),("Gradstein 2004","s"),("Ogg 2012","o")],
         "采用 Gee & Kent 2007。","例如 C1n 老端在 CK 1995 中为 0.78 Ma，在 Ogg 2012 中为 0.781 Ma。","-Tc|g|s|o"),
        ("S","严格匹配编号","只接受标准磁性时编号。拼写不合规范的记录会保留坐标，年龄记为 NaN。","开关，无需数值",
         [("严格匹配","")],"允许忽略大小写、点号和连字符进行匹配。","检查标点与末尾正反极性 n、r。","-S"),
        ("A","保留原始属性","把编号、端点、板块等六项属性附在经度、纬度和年龄之后，便于回溯。","开关，无需数值",
         [("追加属性","")],"只输出经度、纬度和年龄三列。","不能与 -G 同用。","-A"),
        ("G","输出地理点文件","在 GMT/OGR 属性表末尾新增 AnomalyAge，保留点位置。","留空启用，或填 s",
         [("原编号",""),("规范编号","s")],"输出文本表。","需要完整的 OGR 属性名和类型声明，不能同时选 -A。","-G[s]"),
        ("V","日志级别","控制兼容命令的提示量，不改变换算值。","选择日志级别",
         [("静默","q"),("概要","i")],"显示记录数和未知年龄的数量。","遇到 NaN 时先检查编号和年代表。","-V[q|e|w|t|i|c|d]")]:
        result["mlconverter:"+flag]=dict(title=title,zh=effect,hint=hint,picks=picks,fill=hint+"。"+
            "，".join(title+" 填 "+v if v else title+" 只需启用" for title,v in picks),unit="年龄单位 Ma（百万年），选项本身无单位。",
            range="可用写法 "+syntax,unset=unset,depends="输入 GMT/OGR 点表，第二项用 y 取年轻端或 o 取年老端。",syntax=syntax,
            errors=caution,example=" / ".join("-"+flag+v for _,v in picks),orig=syntax,required=False,skip=False)
    return result

MAGNETIC=magnetic_fields()

def attach_magnetic(cat):
    for m in cat.get("modules",[]):
        if m["name"]=="mlconverter":
            m["positionals"][0].update(label="磁性时点表（GMT/OGR）",required=True)
            m["options"]=[dict(id="opt_"+k[-1],flag=k[-1],label=e["title"],type="text",doc=e["orig"],placeholder=e["hint"]) for k,e in MAGNETIC.items()]
    return cat
