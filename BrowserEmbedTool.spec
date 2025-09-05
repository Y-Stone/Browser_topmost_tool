# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_all
from PyInstaller.building.build_main import Analysis, PYZ, EXE, COLLECT

pyside6_data = collect_all('PySide6')

a = Analysis(
	['main.py'],
	datas=pyside6_data[0],
	binaries=pyside6_data[1],
	hiddenimports=pyside6_data[2],
	pathex=[],
	hookspath=[],
	runtime_hooks=[],
	excludes=[],
	cipher=None,
	noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=None)
exe = EXE(
	pyz,
	a.scripts,
	[],
	exclude_binaries=True,
	name='浏览器置顶工具',
	debug=False,
	bootloader_ignore_signals=False,
	strip=False,
	upx=True,
	console=False,
	disable_windowed_traceback=False,
	target_arch=None,
	codesign_identity=None,
	entitlements_file=None,
)
coll = COLLECT(
	exe,
	a.binaries,
	a.zipfiles,
	a.datas,
	strip=False,
	upx=True,
	upx_exclude=[],
	name='浏览器置顶工具'
)
