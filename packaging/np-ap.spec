# PyInstaller spec - one-folder build, asks for admin (the game runs elevated).
# Build: pyinstaller --noconfirm --clean packaging/np-ap.spec --distpath dist --workpath build
import os
from PyInstaller.utils.hooks import collect_data_files

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))

a = Analysis(
    [os.path.join(ROOT, "app.py")],
    pathex=[ROOT],
    datas=[(os.path.join(ROOT, "assets"), "assets")] + collect_data_files("qfluentwidgets"),
    hiddenimports=["win32timezone"],
    excludes=["tkinter", "matplotlib", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets",
              "PySide6.Qt3DCore", "PySide6.QtMultimedia", "PySide6.QtQuick", "PySide6.QtQml"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="np-ap",
    console=False,          # GUI app
    uac_admin=True,         # UAC prompt on start: input to the elevated game needs admin
    upx=False,              # UPX-packed exes trigger far more antivirus false positives
    icon=os.path.join(ROOT, "assets", "icon", "np-ap.ico"),
)
coll = COLLECT(exe, a.binaries, a.datas, name="np-ap", upx=False)
