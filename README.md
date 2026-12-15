# GMT 绘图工作台 4.7 · 集成验证分支

**未通过整体验收。** 此分支以源码为准。旧 EXE 与重复的 release 目录已从该分支移除。可在历史提交 [d084fb1](https://github.com/shuyiheng8-husky/GMT-graphics/tree/d084fb1e3f68383b7af802969aa86d2a06b31050) 找回旧程序、原说明与原始目录。

## 启动

Windows x64 使用 Python 3.11，执行 `python -m pip install PyQt5 Pillow pypdf`，随后执行 `python desktop_app.py`。程序优先使用 gmt/bin/gmt.exe。完整复制项目后再运行，不要从 ZIP 预览窗口启动。示例通过帮助菜单打开，另存到自己的目录。

- [用户手册](docs/用户手册.html) · [PDF](docs/用户手册.pdf) · [Word](docs/用户手册.docx)
- [模块与参数索引](docs/模块与参数索引.html) · [示例](examples)
- [316 项命令验证](verification/cases.csv) · [科研流程](verification/science.csv) · [右键事件](verification/rclick_report.json)

## 已知限制与证据

Linux 使用另行编译的 GMT 6.7.0，海岸线和行政界线来自项目资源。原独立评审文件、cases.txt、last_flow.json 未随仓库提供。用项目现有 census_cases.py 和目录恢复 158 组正例与边界，迁移测试采用独立构造的旧格式冲突夹具。316 项中 295 项通过、17 项失败、4 项证据不足。按成对结果统计，140 个模块通过，14 个失败，4 个受阻。命令测试调用软件构造器和 GMT，不包含逐个从桌面搭建节点。原始测试日志中的机器路径不进入公开分支。

科研流程的 61 项为工作流引擎和原生命令对照，包含隔离测线、跨经线、批处理、动画和 Bash 复跑。中文标题另用文泉驿微米黑、Ghostscript 及 Adobe-GB1 字符映射核对。离线回归采用代理不可用的方式。右键遍历检查 Qt 上下文菜单事件与帮助文本绑定关系。2608 个有名选项中有 4 条目录误抓，语义和示例尚未逐条人工核准。索引内部分示例为语法片段。手册缺 Windows 最终程序截图和录像。旧测试记录已保留在历史提交。

## 构建和复测

- 构建机安装 PyInstaller、PyQt5、Pillow、pypdf，使用 Windows 64 位 Python 3.11 或更新版本执行 `python packaging/windows47.py`。脚本从源码干净构建，生成 Build47 下的候选 ZIP、SHA256 清单及验收记录，重新解压后运行两个启动自测和 EXE 内置命令测试。失败的构建不能作为正式版。内置测试仅应在独立、可写的测试副本运行。
- 开发回归另需 NumPy、pytest、Poppler 命令行及 Bash。执行 `python -m pytest tests`，再执行 `python packaging/census316.py --prepare` 与 `python packaging/science47.py`。使用隔离的测试目录。命令用例会重新创建工作数据。Linux 指定 GMT_BIN 和 GMT_APP_CJK_FONT 可配置测试二进制与中文 TrueType 字体。
- 用 `python packaging/manual47.py --print` 更新手册，另需 Pandoc 和 ReportLab。默认以 gmt_help_zh.json 及 help_updates.py 为数据源。旧 build_help.py 依赖未入库的原始翻译素材。
