# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置。

用法::

    uv run pyinstaller "MOD Manager.spec" --noconfirm

产物位于 ``dist/MOD Manager/``。
"""
import os
import shutil

APP_NAME = 'MOD Manager'

a = Analysis(
    ['run.py'],
    pathex=[],
    binaries=[],
    datas=[('assets', 'assets'), ('resources', 'resources')],
    hiddenimports=[],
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
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/favicon.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name=APP_NAME,
)

# ---------------------------------------------------------------------------
# PyInstaller 6.x 会把 datas 收集到输出目录下的 "_internal" 子目录里，而本程序
# 是按「可执行文件所在目录」来解析 assets/ 与 resources/ 的
# （见 utils/paths.py 的 base_dir()）。因此这里把它们上移一级，否则打包版既没有
# 窗口图标，也读不到角色头像 —— 而且 ensure_app_directories() 还会在 exe 同级创建
# 空目录，让人误以为资源已经就位。
#
# 注意：config/ 不在此列。它属于可写的用户数据，运行时由 config_path() 在 exe
# 同级自动创建，不应随包分发。
# ---------------------------------------------------------------------------
_dist = os.path.join(DISTPATH, APP_NAME)
for _name in ('assets', 'resources'):
    _src = os.path.join(_dist, '_internal', _name)
    if os.path.isdir(_src):
        _dst = os.path.join(_dist, _name)
        shutil.rmtree(_dst, ignore_errors=True)
        shutil.move(_src, _dst)
