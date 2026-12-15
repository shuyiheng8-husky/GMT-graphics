# GMT-graphics

一个GMT零代码的绘图工具

## Windows 安装版（推荐）

在 [GitHub Releases](https://github.com/shuyiheng8-husky/GMT-graphics/releases/latest) 下载：

- `GMT-Graphics-Setup-1.0.0.exe`：完整的离线安装程序（约 233 MB），内含本软件、Python 运行环境、GMT 6.7.0 和示例数据。双击后按向导安装，不需要另装 Python、GMT 或联网下载。
- `GMT-Graphics-Uninstaller-1.0.0.exe`：单独提供的自动卸载程序。双击后会找到本机安装并移除程序文件、快捷方式、Windows 登记及安装目录里的运行输出。

安装程序默认装到当前用户的 `%LOCALAPPDATA%\Programs\GMT Graphics`，不需要管理员权限；可选是否创建桌面快捷方式，并在开始菜单和 Windows「已安装的应用」中登记。**卸载会删除安装目录里的 `output`、`work`、`uploads`、`cpt_user` 等运行数据，请先另存要保留的图件和工程。** 卸载不会删除公共临时目录 `C:\Users\Public\gmt_stage`。

系统要求：Windows 10 版本 1809 或更高版本 / Windows 11，x64 兼容处理器，约 480 MB 磁盘空间。安装包与卸载器目前未做商业代码签名，Windows 首次运行时可能显示「未知发布者」提示。

安装版由 [packaging/installer](packaging/installer) 下的 Inno Setup 脚本构建：`powershell -ExecutionPolicy Bypass -File packaging\installer\build.ps1 -Version 1.0.0`。

# GMT 绘图工具

## 打开
双击 `GMT绘图工具.exe`，或运行 `start_gui.bat` / `python desktop_app.py`。
这是桌面窗口，不打开浏览器。关掉窗口即退出。
工具栏有「代码预览」和「全图预览」。色标列表画的是 CPT 文件里的颜色。参数按每个模块自己的说明来，不要把同一个字母理解成同一种东西。
拷走时连同 `gmt`、`sample`、`module_catalog.json` 一起带走。双击 `GMT绘图工具.exe` 即可绘图，不需要另装 Python。网格路径里可以有中文：程序会把文件复制到 `C:\Users\Public\gmt_stage` 再交给 GMT，并写下 `path_map.txt` 对照原来的文件。发布目录名仍用 `release\gmt_app`。

导出的脚本是 Bash。在这台机器上用 `D:\Git\bin\bash.exe`。运行前把 `gmt\bin` 加进 PATH，并把 `GMT_SHAREDIR` 指到 `gmt\share`。图形界面本身不依赖 Bash。

调试网页（不是正式界面）：`python server.py --http`

## 目录
- GMT绘图工具.exe — 界面程序（已打包 Python/Pillow，无需另装 Python）
- gmt\ — 捆绑的 GMT 6.7.0（bin/share/…）。程序优先用这里的 gmt.exe
- static\ sample\ output\ uploads\ work\
- GMT功能覆盖清单.md — 模块覆盖表

## 依赖
- 不需要单独安装 Python
- 不需要单独安装 GMT（已捆绑）；若捆绑目录缺失则回退系统 GMT
- 中文标题需要系统字体（微软雅黑等）

详细功能见 GMT功能覆盖清单.md
