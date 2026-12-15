# GMT-graphics

一个GMT零代码的绘图工具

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
