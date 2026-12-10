# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for packaging HyperDow11 Fluent Desktop UI into HyperDow11.exe."""

from pathlib import Path

ROOT = Path(SPECPATH)

datas = [
    (str(ROOT / "hyperdow11" / "catalog.json"), "hyperdow11"),
    (str(ROOT / "antigravity"), "antigravity"),
    (str(ROOT / "terminal"), "terminal"),
    (str(ROOT / "scripts"), "scripts"),
]

hiddenimports = [
    "qfluentwidgets",
    "qframelesswindow",
    "darkdetect",
]

a = Analysis(
    [str(ROOT / "app.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["PySide6.QtWebEngine", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtPdf"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="HyperDow11",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    uac_admin=True,
)
