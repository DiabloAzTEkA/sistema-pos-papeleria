# -*- mode: python ; coding: utf-8 -*-
"""Especificación PyInstaller ultra-ligera para Pape_POS.exe (sin CustomTkinter ni Matplotlib)."""
from PyInstaller.utils.hooks import collect_all

datas = [('assets', 'assets')]
binaries = []
hiddenimports = [
    'gui.login',
    'gui.menu_principal',
    'gui.modal_buscador',
    'gui.pantalla_ventas',
    'gui.pantalla_inventario',
    'gui.pantalla_clientes',
    'gui.pantalla_proveedores',
    'gui.pantalla_gastos',
    'gui.pantalla_mermas',
    'gui.pantalla_promociones',
    'gui.pantalla_usuarios',
    'gui.pantalla_dashboard',
]

tmp_ret = collect_all('fpdf')
datas += tmp_ret[0]
binaries += tmp_ret[1]
hiddenimports += tmp_ret[2]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'customtkinter', 'darkdetect', 'matplotlib', 'numpy', 'scipy',
        'pyodbc', 'faker', 'pytest', 'unittest', 'fontTools',
    ],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Pape_POS',
    icon='assets/logopape.ico',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
