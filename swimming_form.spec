# swimming_form.spec
# PyInstaller spec file — run with: pyinstaller swimming_form.spec

from PyInstaller.building.api import PYZ, EXE, COLLECT
from PyInstaller.building.build_main import Analysis
import sys, os

block_cipher = None
browsers_path = os.environ.get(
    "PLAYWRIGHT_BROWSERS_PATH",
    os.path.expanduser(r"~\AppData\Local\ms-playwright")
)

a = Analysis(
    ["main.py"],
    pathex=["."],
    binaries=[],
    datas=[
        # Bundle the .env.example so users know what to configure
        (".env.example", "."),
        (".env", "."),
        # CustomTkinter theme assets
        (".venv/Lib/site-packages/customtkinter", "customtkinter"),
        (browsers_path, "playwright_browsers"),
    ],
    hiddenimports=[
        "urllib",
        "customtkinter",
        "playwright",
        "playwright.async_api",
        "dotenv",
        "asyncio",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter.test",
        "unittest",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SwimmingFormAutomation",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,        # no black terminal window
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="./icon.ico",   # uncomment and add icon if you have one
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="SwimmingFormAutomation",
)
