# GMT 绘图工具

Windows 桌面版 GMT 零代码绘图工具。本安装包已包含界面程序、GMT 6.7.0 和示例数据，**无需另装 Python 或 GMT**。

## 启动

- 双击桌面快捷方式「GMT 绘图工具」。
- 或打开开始菜单 →「GMT 绘图工具」→「GMT 绘图工具」。

默认安装位置为 `%LOCALAPPDATA%\Programs\GMT Graphics`。这是一个当前用户安装，不写入系统级的 Program Files，也不需要管理员权限。

## 数据与输出

程序会在安装目录下使用这些位置：

- `output\`：运行结果、导出的图片和工程备份
- `uploads\`：导入到工作流的数据副本
- `work\`：GMT 的任务目录
- `cpt_user\`、`ui_prefs.json`、`last_flow.json`、`last_session.json`：自定义色标、偏好和最近的流程

**卸载会删除整个安装目录，包括以上生成的输出与工程文件。** 如要保留作品，请在卸载前把它们复制到安装目录以外的位置。

程序处理中文路径时会在 `C:\Users\Public\gmt_stage` 建立公共临时文件中转目录。该目录不属于安装目录，卸载器不会擅自删除，可在确认没有程序正在使用后手动清理。

## 卸载

以下任一方式均可：

1. Windows 设置 → 应用 → 已安装的应用 →「GMT 绘图工具」→ 卸载；
2. 开始菜单 →「GMT 绘图工具」→「卸载 GMT 绘图工具」；
3. 双击 Release 中单独的 `GMT-Graphics-Uninstaller-1.0.0.exe`（适合无法打开开始菜单时使用）。

卸载会移除程序文件、开始菜单与桌面快捷方式、Windows 的安装登记，以及上文列出的安装目录内运行数据。卸载后如需再次使用，请重新运行安装程序。

## 系统要求

- Windows 10 版本 1809 或更高版本，或 Windows 11
- x64 处理器架构（支持 Windows 11 ARM64 上的 x64 兼容层）
- 约 480 MB 可用磁盘空间

## 项目主页

- 源码与问题反馈：<https://github.com/shuyiheng8-husky/GMT-graphics>
- 下载与更新：<https://github.com/shuyiheng8-husky/GMT-graphics/releases>

详细模块覆盖情况见安装目录中的《GMT功能覆盖清单.md》，已知未完成事项见《未完成事项.md》。
