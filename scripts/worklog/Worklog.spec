# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Worklog menu bar application.
"""

import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Get the directory containing this spec file
SPEC_DIR = os.path.dirname(os.path.abspath(SPEC))

# Collect all data files
datas = [
    # UI files
    (os.path.join(SPEC_DIR, 'ui', 'settings.html'), 'ui'),
    (os.path.join(SPEC_DIR, 'ui', 'settings.js'), 'ui'),
    (os.path.join(SPEC_DIR, 'ui', 'styles.css'), 'ui'),
    (os.path.join(SPEC_DIR, 'ui', 'report.html'), 'ui'),
    (os.path.join(SPEC_DIR, 'ui', 'report.js'), 'ui'),
    # Menu bar icons
    (os.path.join(SPEC_DIR, 'assets', 'icon_recording.png'), 'assets'),
    (os.path.join(SPEC_DIR, 'assets', 'icon_recording@2x.png'), 'assets'),
    (os.path.join(SPEC_DIR, 'assets', 'icon_paused.png'), 'assets'),
    (os.path.join(SPEC_DIR, 'assets', 'icon_paused@2x.png'), 'assets'),
]

# Hidden imports for rumps and pywebview
hiddenimports = [
    'rumps',
    'webview',
    'webview.platforms.cocoa',
    'Foundation',
    'AppKit',
    'WebKit',
    'objc',
    'PyObjCTools',
]

a = Analysis(
    [os.path.join(SPEC_DIR, 'app.py')],
    pathex=[SPEC_DIR],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name='Worklog',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # No console window
    disable_windowed_traceback=False,
    argv_emulation=False,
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
    name='Worklog',
)

app = BUNDLE(
    coll,
    name='Worklog.app',
    icon=os.path.join(SPEC_DIR, 'resources', 'Worklog.icns') if os.path.exists(os.path.join(SPEC_DIR, 'resources', 'Worklog.icns')) else None,
    bundle_identifier='com.oratta.worklog',
    info_plist={
        'CFBundleName': 'Worklog',
        'CFBundleDisplayName': 'Worklog',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'LSUIElement': True,  # Hide from Dock (menu bar app)
        'LSBackgroundOnly': False,
        'NSHighResolutionCapable': True,
        'NSScreenCaptureUsageDescription': 'Worklogはスクリーンショットを取得して作業ログを記録します。',
        'NSAppleEventsUsageDescription': 'Worklogはシステムイベントを使用してログイン項目を管理します。',
    },
)
