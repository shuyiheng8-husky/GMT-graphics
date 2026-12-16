# Windows 安装程序与独立卸载器

这一目录是发布版安装程序的源码。正式发布物不提交进 Git，由 `build.ps1` 生成到仓库根目录的 `BuildInstaller\`，再上传到 GitHub Releases。

## 产物

- `GMT-Graphics-Setup-<版本>.exe`：Inno Setup 6.7.3 生成的 x64 安装向导，从当前检出的源码生成离线程序和资源。默认安装到 `%LOCALAPPDATA%\Programs\GMT Graphics`，登记卸载项、生成卸载器，创建开始菜单快捷方式，桌面快捷方式由安装向导里的任务复选框控制。
- `GMT-Graphics-Uninstaller-<版本>.exe`：独立的 C# WinForms 卸载向导（.NET Framework 4.x，系统自带），通过安装器和自定义注册表登记定位 Inno 卸载器，调用它完成卸载并检查是否清理干净。支持 `/S` 静默模式和 `--target=<目录>` 供自动化验证。
- `SHA256SUMS.txt`：两个产物的 SHA-256。

## 构建

环境要求：

- Windows 10 1809+ / Windows 11 x64
- Inno Setup 6.7.3（默认查找 `%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe`，或通过 `-ISCC` 指定）
- .NET Framework 4.x 自带的 `csc.exe`
- 本仓库完整检出，含根目录的 gmt、sample、examples、static、模块目录和中文帮助库
- Python 3.11 x64，运行 `python -m pip install PyQt5 Pillow pypdf pyinstaller`

在仓库根目录运行：

```powershell
powershell -ExecutionPolicy Bypass -File packaging\installer\build.ps1 -Version 1.0.1
```

构建脚本会先编译独立卸载器，再编译桌面源码并运行参数绑定自检，通过后调用 `ISCC.exe` 生成安装器，最后在 `BuildInstaller\SHA256SUMS.txt` 写入校验值。版本号必须是三段数字形式，例如 `1.2.0`。

## 安装与卸载行为

- 安装时只写当前用户位置，不请求管理员权限；`gmt\Uninstall.exe` 是 GMT 上游的卸载器，已被有意排除，避免误调用系统 GMT6 的卸载登记。
- 卸载时由 Inno Setup 的 `unins000.exe` 移除安装清单、快捷方式、自定义登记和卸载登记。`[UninstallDelete]` 还会删除 `output\`、`uploads\`、`work\`、`cpt_user\`、`ui_prefs.json`、`last_flow.json`、`last_session.json` 等运行中产生的数据，因此卸载会删除用户留在安装目录内的图件和工程，应用内 README 与安装说明已明确提示先另存。
- 公共中转缓存 `C:\Users\Public\gmt_stage` 不属于安装目录，不会被擅自删除。
- 安装器和卸载器目前没有代码签名证书，所以未签名；Windows SmartScreen 可能提示未知发布者。

## 自动化测试分支

`GMT-Graphics.iss` 包含 `QA_ISOLATED` 编译开关，仅用于受管桌面里不能写入工作区外开始菜单/注册表的隔离验证：它把快捷方式建到 `{app}\qa-shortcuts` 并关闭卸载登记；正式构建不定义这个宏。隔离版与正式版使用相同的载荷、安装引擎和卸载入口。

独立卸载器的 `--target=<安装目录>` 也是测试/故障恢复用的显式指定目标，会验证该目录确实含有 `GMT绘图工具.exe` 和 `gmt\` 后才操作。
