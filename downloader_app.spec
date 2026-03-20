# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

# Find where nicegui is installed so we can bundle its static files
import nicegui
nicegui_path = Path(nicegui.__file__).parent

a = Analysis(
    ['downloader_app.py'],
    pathex=[],
    binaries=[],
    datas=[
        (str(nicegui_path), 'nicegui'),   # bundle NiceGUI static assets
    ],
    hiddenimports=[
        'nicegui',
        'pystray',
        'PIL',
        'requests',
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='BulkDownloader',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,          # No terminal window
    windowed=True,          # Silent background app
    icon=None,              # Add your own .ico file path here if you have one
)
