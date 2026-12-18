[CmdletBinding()]
param(
    [ValidatePattern('^\d+\.\d+\.\d+$')]
    [string]$Version = '1.0.1',

    [string]$ISCC = '',

    [switch]$SkipInstaller
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$outDir = Join-Path $root 'BuildInstaller'
$payload = Join-Path $outDir ('payload-' + [guid]::NewGuid().ToString('N'))
$csc = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$icon = Join-Path $root 'static\icon.ico'
$source = Join-Path $PSScriptRoot 'Uninstaller.cs'
$manifest = Join-Path $PSScriptRoot 'Uninstaller.manifest'
$uninstallerName = "GMT-Graphics-Uninstaller-$Version.exe"
$uninstaller = Join-Path $outDir $uninstallerName
$installerName = "GMT-Graphics-Setup-$Version.exe"

if (-not $ISCC) {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'),
        (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
        (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe')
    )
    $ISCC = $candidates | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -First 1
}

if (-not (Test-Path -LiteralPath $csc)) {
    throw "找不到 .NET Framework C# 编译器：$csc"
}
if (-not $SkipInstaller -and (-not $ISCC -or -not (Test-Path -LiteralPath $ISCC))) {
    throw '找不到 Inno Setup 6 的 ISCC.exe，请安装 Inno Setup 6.7.3 或通过 -ISCC 指定路径。'
}
if (-not (Test-Path -LiteralPath $icon)) {
    throw "找不到应用图标：$icon"
}
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$generatedVersion = Join-Path $outDir 'Uninstaller.Version.g.cs'

$assemblyInfo = @(
    'using System.Reflection;'
    '[assembly: AssemblyTitle("GMT 绘图工具 卸载程序")]'
    '[assembly: AssemblyDescription("卸载 GMT 绘图工具及其安装快捷方式和系统登记")]'
    '[assembly: AssemblyCompany("shuyiheng8-husky")]'
    '[assembly: AssemblyProduct("GMT 绘图工具")]'
    '[assembly: AssemblyCopyright("Copyright (C) 2026 shuyiheng8-husky")]'
    "[assembly: AssemblyVersion(""$Version.0"")]"
    "[assembly: AssemblyFileVersion(""$Version.0"")]"
    "[assembly: AssemblyInformationalVersion(""$Version"")]"
)
Set-Content -LiteralPath $generatedVersion -Value $assemblyInfo -Encoding utf8

Write-Host 'Building standalone uninstaller...'
$cscArgs = @(
    '/nologo', '/target:winexe', '/platform:anycpu', '/optimize+', '/codepage:65001',
    "/win32icon:$icon", "/win32manifest:$manifest", "/out:$uninstaller",
    '/reference:System.dll', '/reference:System.Drawing.dll', '/reference:System.Windows.Forms.dll',
    $source, $generatedVersion
)
& $csc @cscArgs
if ($LASTEXITCODE -ne 0) {
    throw "C# 卸载器编译失败，退出码 $LASTEXITCODE"
}
Remove-Item -LiteralPath $generatedVersion -Force
if (-not (Test-Path -LiteralPath $uninstaller)) {
    throw '卸载器编译后没有找到输出文件。'
}

if (-not $SkipInstaller) {
    Write-Host 'Building the desktop app from current sources...'
    New-Item -ItemType Directory -Path $payload | Out-Null
    $spec = Join-Path $root 'packaging\GMT绘图工具.spec'
    & python -m PyInstaller --clean -y --distpath $payload --workpath (Join-Path $outDir 'pyinstaller') $spec
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $payload 'GMT绘图工具.exe'))) {
        throw '当前源码编译失败，已停止构建安装包。'
    }
    foreach ($asset in @('compat67.py','chron67.py','gmt','static','sample','examples','module_catalog.json','gmt_help_zh.json')) {
        Copy-Item -LiteralPath (Join-Path $root $asset) -Destination $payload -Recurse
    }
    if (Test-Path -LiteralPath (Join-Path $root 'docs')) {
        Copy-Item -LiteralPath (Join-Path $root 'docs') -Destination $payload -Recurse
    }
    $probe = Start-Process -FilePath (Join-Path $payload 'GMT绘图工具.exe') -ArgumentList '--selftest','--param-check' -WorkingDirectory $payload -Wait -PassThru
    if ($probe.ExitCode -ne 0) { throw "参数绑定自检失败，退出码 $($probe.ExitCode)" }
    Write-Host 'Building installer with Inno Setup...'
    $iss = Join-Path $PSScriptRoot 'GMT-Graphics.iss'
    & $ISCC "/DPayloadDir=$payload" "/DMyAppVersion=$Version" "/O$outDir" $iss
    if ($LASTEXITCODE -ne 0) {
        throw "Inno Setup 编译失败，退出码 $LASTEXITCODE"
    }
    Remove-Item -LiteralPath $payload -Recurse -Force
}

$artifacts = Get-ChildItem -LiteralPath $outDir -File |
    Where-Object { $_.Name -in @($installerName, $uninstallerName) } |
    Sort-Object Name
if (-not $SkipInstaller -and $artifacts.Count -ne 2) {
    throw "构建产物数量不对：期望 2 个，实际 $($artifacts.Count) 个。"
}

$hashLines = foreach ($file in $artifacts) {
    $hash = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    "$hash  $($file.Name)"
}
Set-Content -LiteralPath (Join-Path $outDir 'SHA256SUMS.txt') -Value $hashLines -Encoding ascii

Write-Host ''
Write-Host 'Build complete:'
$artifacts | ForEach-Object {
    '{0,12:N1} MB  {1}' -f ($_.Length / 1MB), $_.FullName
}
Write-Host (Join-Path $outDir 'SHA256SUMS.txt')
