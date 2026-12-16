# -*- mode: python ; coding: utf-8 -*-
import os

root = os.path.abspath(os.path.join(SPECPATH, ".."))
icon = os.path.join(root, "static", "icon.ico")

a = Analysis(
    [os.path.join(root, "desktop_app.py")],
    pathex=[root, os.path.join(root, "packaging")],
    binaries=[],
    datas=[
        (os.path.join(root, "static", "icon.png"), "static"),
        (os.path.join(root, "static", "icon.jpg"), "static"),
        (os.path.join(root, "static", "icon.ico"), "static"),
    ],
    hiddenimports=["census316", "census_cases", "help_updates", "param_guide", "pypdf", "gmt_modules_ext", "gmt_semantics", "cpt_colors", "gmt_icons", "server"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="GMT绘图工具",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon,
)
