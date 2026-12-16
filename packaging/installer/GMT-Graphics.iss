; GMT 绘图工具 Windows x64 安装器（Inno Setup 6.7.3+）
; 构建入口：packaging\installer\build.ps1

#ifndef MyAppVersion
  #define MyAppVersion "1.0.1"
#endif

#define MyAppName "GMT 绘图工具"
#define MyAppPublisher "shuyiheng8-husky"
#define MyAppURL "https://github.com/shuyiheng8-husky/GMT-graphics"
#define MyAppExeName "GMT绘图工具.exe"
#define MyAppId "{{FDA7D7E6-B19B-4F26-8776-59FCE278975A}"
#ifndef PayloadDir
  #error Run build.ps1 to compile the current desktop sources.
#endif

[Setup]
AppId={#MyAppId}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
AppComments=GMT 零代码绘图工具（Windows x64，离线安装包）
VersionInfoVersion={#MyAppVersion}.0
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoDescription={#MyAppName} 安装程序
VersionInfoCompany={#MyAppPublisher}
VersionInfoCopyright=Copyright (C) 2026 {#MyAppPublisher}

DefaultDirName={localappdata}\Programs\GMT Graphics
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=auto
AllowNoIcons=yes
PrivilegesRequired=lowest
UsedUserAreasWarning=no
SetupLogging=yes
Uninstallable=yes
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
#ifdef QA_ISOLATED
CreateUninstallRegKey=no
OutputDir=..\..\qa\build
OutputBaseFilename=GMT-Graphics-Setup-QA
#else
CreateUninstallRegKey=yes
OutputDir=..\..\BuildInstaller
OutputBaseFilename=GMT-Graphics-Setup-{#MyAppVersion}
#endif
SetupIconFile={#PayloadDir}\static\icon.ico
WizardStyle=modern
Compression=lzma2/ultra64
SolidCompression=yes
LZMAUseSeparateProcess=yes

ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
CloseApplications=yes
RestartApplications=no
ChangesAssociations=no

[Languages]
Name: "chinesesimplified"; MessagesFile: "ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; 只排除 GMT 上游自带的卸载器，避免它去调用系统 GMT6 的卸载登记。
; 本安装器的卸载由 Inno Setup 生成的 {app}\unins000.exe 负责。
Source: "{#PayloadDir}\*"; DestDir: "{app}"; Excludes: "gmt\Uninstall.exe,README.md"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "app-README.md"; DestDir: "{app}"; DestName: "README.md"; Flags: ignoreversion
Source: "app-安装与卸载说明.txt"; DestDir: "{app}"; DestName: "安装与卸载说明.txt"; Flags: ignoreversion
Source: "..\..\GMT功能覆盖清单.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
#ifdef QA_ISOLATED
; 自动化隔离测试用：当前受管会话不允许子进程写开始菜单和注册表，
; 把快捷方式建在安装目录里，其余解包、安装和卸载流程与正式包相同。
Name: "{app}\qa-shortcuts\Programs\{#MyAppName}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\static\icon.ico"; Comment: "启动 GMT 绘图工具"
Name: "{app}\qa-shortcuts\Programs\{#MyAppName}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"; IconFilename: "{app}\static\icon.ico"; Comment: "卸载 GMT 绘图工具"
Name: "{app}\qa-shortcuts\Desktop\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\static\icon.ico"; Comment: "启动 GMT 绘图工具"; Tasks: desktopicon
#else
Name: "{autoprograms}\{#MyAppName}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\static\icon.ico"; Comment: "启动 GMT 绘图工具"
Name: "{autoprograms}\{#MyAppName}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"; IconFilename: "{app}\static\icon.ico"; Comment: "卸载 GMT 绘图工具"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\static\icon.ico"; Comment: "启动 GMT 绘图工具"; Tasks: desktopicon
#endif

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\README.md"; Description: "查看安装、使用与卸载说明"; Flags: shellexec nowait postinstall skipifsilent unchecked

#ifndef QA_ISOLATED
[Registry]
Root: HKCU; Subkey: "Software\shuyiheng8-husky\GMT Graphics"; ValueType: string; ValueName: "InstallPath"; ValueData: "{app}"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\shuyiheng8-husky\GMT Graphics"; ValueType: string; ValueName: "Uninstaller"; ValueData: "{uninstallexe}"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\shuyiheng8-husky\GMT Graphics"; ValueType: string; ValueName: "Version"; ValueData: "{#MyAppVersion}"; Flags: uninsdeletekey
#endif

[UninstallDelete]
; 程序运行时在安装目录生成的用户数据、偏好与缓存也随卸载移除。
Type: filesandordirs; Name: "{app}\output"
Type: filesandordirs; Name: "{app}\uploads"
Type: filesandordirs; Name: "{app}\work"
Type: filesandordirs; Name: "{app}\cpt_user"
Type: files; Name: "{app}\ui_prefs.json"
Type: files; Name: "{app}\last_flow.json"
Type: files; Name: "{app}\last_session.json"
Type: files; Name: "{app}\last_session.tmp"
Type: files; Name: "{app}\gmt.history"
