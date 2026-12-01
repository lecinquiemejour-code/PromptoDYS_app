# -*- mode: python ; coding: utf-8 -*-
import os
import sys
import tomllib

from packaging.version import Version

# Version de référence : celle de pyproject.toml (SPECPATH = dossier du spec, fourni par PyInstaller)
with open(os.path.join(SPECPATH, 'pyproject.toml'), 'rb') as f:
    VERSION = tomllib.load(f)['project']['version']  # format PEP 440, ex. 1.3.0b3


def windows_version_info(version):
    """Métadonnées Windows de l'exe (Propriétés > Détails), tirées de la version du projet."""
    # Import réservé à Windows : versioninfo importe pefile, absent ailleurs
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo,
        StringFileInfo,
        StringStruct,
        StringTable,
        VarFileInfo,
        VarStruct,
        VSVersionInfo,
    )

    # Windows attend 4 nombres : 1.3.0b3 donne (1, 3, 0, 0), la chaîne garde le b3
    numbers = (Version(version).release + (0, 0, 0, 0))[:4]
    return VSVersionInfo(
        ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
        kids=[
            StringFileInfo([
                StringTable('040C04B0', [  # Français (France), Unicode
                    StringStruct('CompanyName', 'PromptoDYS'),
                    StringStruct('FileDescription', 'Assistant IA pour élèves DYS - Correction et amélioration de notes'),
                    StringStruct('FileVersion', version),
                    StringStruct('InternalName', 'PromptoDYS'),
                    StringStruct('LegalCopyright', 'Copyright (C) 2026 lecinquiemejour - GPL v3'),
                    StringStruct('OriginalFilename', 'PromptoDYS.exe'),
                    StringStruct('ProductName', 'PromptoDYS'),
                    StringStruct('ProductVersion', version),
                ]),
            ]),
            VarFileInfo([VarStruct('Translation', [1036, 1200])]),  # Français, Unicode
        ],
    )


# Bundle React sans ses source maps (.map) : elles ne servent qu'aux DevTools de Chrome,
# et restent dans build_web/ pour déboguer en développement
STATIC_DATAS = [
    (os.path.join(root, name), os.path.relpath(root, SPECPATH))
    for root, _dirs, files in os.walk(os.path.join(SPECPATH, 'build_web', 'static'))
    for name in files
    if not name.endswith('.map')
]


a = Analysis(
    ['askGeminiPrompto.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('build_web/index.html', 'build_web'),
        *STATIC_DATAS,
        ('build_web/fonts', 'build_web/fonts'),
        ('build_web/asset-manifest.json', 'build_web'),
        ('build_web/favicon.png', 'build_web'),
        ('promptodys.prompt', '.'),
        ('assets/prompto.png', 'assets'),  # Icône et logo de l'application
    ],
    hiddenimports=[
        'eel',
        'google.genai',
        'reportlab',
        'gevent',
        'gevent.socket',
        'gevent.ssl',
    ],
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
    name='PromptoDYS',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # ⚠️ UPX désactivé pour réduire faux positifs antivirus
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Mode fenêtré pour version finale (pas de console)
    # Métadonnées Windows (version, description) : réduisent les faux positifs antivirus
    version=windows_version_info(VERSION) if sys.platform == 'win32' else None,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)