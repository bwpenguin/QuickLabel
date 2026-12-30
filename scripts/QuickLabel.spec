from pathlib import Path
from PyInstaller.utils.hooks import copy_metadata
from PyInstaller.utils.win32.versioninfo import VSVersionInfo, FixedFileInfo, StringFileInfo, StringTable, StringStruct, VarFileInfo, VarStruct
from quicklabel import __version__, DISPLAY_VERSION, WINDOWS_VERSION, PRERELEASE
import tomllib

root = Path(SPECPATH).parent
v = tomllib.loads((root/"pyproject.toml").read_text(encoding="utf8"))["project"]["version"]
if __version__ != v:
    raise RuntimeError("Reinstall the editable package after changing the version.")
nums = WINDOWS_VERSION
v = DISPLAY_VERSION
info = VSVersionInfo(ffi=FixedFileInfo(filevers=nums,prodvers=nums,fileType=1,OS=0x40004,mask=0x3f,flags=2 if PRERELEASE else 0),
    kids=[StringFileInfo([StringTable("040904B0",[StringStruct("ProductName","QuickLabel"),
        StringStruct("FileVersion",v),StringStruct("ProductVersion",v)])]),
        VarFileInfo([VarStruct("Translation",[1033,1200])])])
# -*- mode: python ; coding: utf-8 -*-
a = Analysis([str(root/'src/quicklabel/__main__.py')], pathex=[str(root/"src")], binaries=[], datas=copy_metadata("quicklabel")+[(str(root/"assets/QuickLabel.svg"),"quicklabel/assets"),(str(root/"docs/user-guide.md"),"quicklabel/help")], hiddenimports=["quicklabel.assets","quicklabel.help"],
             excludes=['pytest','pytestqt','PySide6.QtTest'], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz,a.scripts,[],exclude_binaries=True,name='QuickLabel',icon=str(root/"assets/QuickLabel.ico"),version=info,console=False,upx=False)
coll = COLLECT(exe,a.binaries,a.datas,strip=False,upx=False,name='QuickLabel')
