# GMT Graphics · 节点式绘图工作台

在画布中添加模块，连接数据或图层，选中节点配置参数。建议先打开 `examples/depth.gmtflow.json`。这是一个由 makecpt、meca 和 colorbar 组成的模拟地震目录示例。

## 启动

- Windows x64 便携包解压到可写目录，双击 `GMT-Graphics.exe`。保留 runtime、gmt 和 JSON 数据文件。旧版 1.0.0 安装包不包含本次界面。
- 从源码运行时使用 Python 3.11 及以上版本，在根目录执行 `python -m pip install PyQt5 Pillow pypdf`，再执行 `python desktop_app.py`。Windows 优先加载 gmt/bin/gmt.exe，其他系统请提供本机 GMT 6.7.0 和 Ghostscript。
- Windows 安装器从当前源码构建，见 [构建说明](packaging/installer/README.md)。历史发布物不参与编译。安装版卸载会移除安装目录内的工作数据，工程和图件应另存。
- 便携包使用独立 GUI 启动器及随包 Python。启动器从项目根目录执行 `zig cc -target x86_64-windows-gnu -O2 -municode -Wl,--subsystem,windows packaging/launcher.c packaging/launcher.rc -o GMT-Graphics.exe` 生成。安装器使用 PyInstaller。
- 便携程序是用于验证的版本，尚未完成 Windows 验收。手册由 `python packaging/manual47.py --print` 生成，依赖 Pandoc 与 ReportLab。

## 参数与图件

- 在参数栏输入“节面”或区分大小写的 `-T`、`-t`。右击参数名称、选项标记、值框和预设按钮都能看说明。点击预设可填入起始值，手改后按回车确认。“清除”会停用该项。
- `meca.gmtflow.json` 使用模拟的七列震源目录。`coupe.gmtflow.json` 展示剖面。注意两者的 `-A` 和 `-D` 含义不同。机制解的两个节面不能直接确定真实断层面。
- `meca` 根据有效事件深度重新拉伸色带。修改目录或深度区间后，请先点击“按事件深度更新上游色带”，并检查图例。带列变换的输入需要手动核定。
- 桌面程序支持命令、脚本预览和图窗导出。保留原来的矢量 PDF。示例数据和预设仅用于学习或试绘。
- 运行 `python desktop_app.py --selftest --param-check` 可验证帮助库和界面参数绑定。完整回归见 tests，316 条命令用例由 packaging/census316.py 执行。已知限制及复测结果见 [验证记录](validation.md)。
