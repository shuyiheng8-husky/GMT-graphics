# 参数面板与 GMT 6.7.0 验证记录

2026-12-16，Linux x64、Qt 5 离屏窗口、本机构建的 GMT 6.7.0。

- `python -m pytest -q tests` 共 58 条通过。界面遍历覆盖 158 个模块、2,604 个显示参数和 20,550 个控件。目录里的 docs:o、gmtinfo:R、gmtselect:j、grdcut:j 没有作为独立选项发送。遍历证明右键可触发对应帮助，不能证明每条专业释义都准确。
- meca 和 coupe 各实际生成 6 张图。普通填色、双节面、节面 1、节面 2 的像素结果两两不同。0+p0.5p,black 和 0/0.5p,black 两种写法各自产生一致像素。深度示例同时运行 makecpt、meca、colorbar，检查三个机制解的颜色与对应色标区间相符。
- 旧记录 316 条中 301 条通过，15 条失败。复测这 15 条后，038P、063P、089B、110P、110B 达到各自断言。089B 和 110B 是前置拒绝无效输入。038P 在本地 Release 编译环境通过，旧环境曾发生断言失败。063P 通过 -M 启用 GDAL 读写。110P 的 Carter 表只新增一个缺失的说明行，未改正数值或顺序。
- 仍失败的有 023P fzanalyzer、024B 和 024P fzblender、104P mgd77header、108P mgd77manage、112B 和 112P mlconverter、134P sphdistance、154P x2sys_merge、157P x2sys_solve。请勿将失败输出用于研究。两点球面距离用例被三角剖分的最少输入点数检查拦截。
- 原记录与增量复测是分开的两组证据。没有将两者合计为同一次测试。当前便携版的 Windows GUI 启动器为交叉编译产物，仍缺 Windows 原生的完整 EXE 验收。GitHub 工作流使用 PyInstaller 另行构建和检验，不能替代这个便携文件的验收。
