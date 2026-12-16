# -*- mode: python ; coding: utf-8 -*-
# PyInstaller recipe for Deslib.  Build with:  .\build.ps1   (or)  pyinstaller Deslib.spec

block_cipher = None

# Only PyQt6 (Core/Gui/Widgets/Network) and PyMuPDF are needed. Everything below
# tends to be dragged in from a busy global site-packages via optional imports.
EXCLUDES = [
    "tkinter", "unittest", "pydoc_data", "test", "IPython", "jupyter", "notebook",
    "numpy", "scipy", "pandas", "pyarrow", "matplotlib", "PIL", "cv2", "sklearn",
    "onnxruntime", "onnx", "torch", "pymupdf.layout", "pymupdf4llm", "fitz_new",
    "botocore", "boto3", "s3transfer", "cryptography", "lxml", "pydantic", "pydantic_core",
    "jinja2", "yaml", "requests", "urllib3", "certifi", "charset_normalizer", "fontTools",
    "PyQt6.QtWebEngineCore", "PyQt6.QtWebEngineWidgets", "PyQt6.QtWebChannel", "PyQt6.QtQml",
    "PyQt6.QtQuick", "PyQt6.QtMultimedia", "PyQt6.QtBluetooth", "PyQt6.QtPdf", "PyQt6.QtPdfWidgets",
    "PyQt6.QtSql", "PyQt6.QtTest", "PyQt6.Qt3DCore", "PyQt6.QtCharts", "PyQt6.QtDesigner",
    "PyQt6.QtOpenGL", "PyQt6.QtOpenGLWidgets", "PyQt6.QtSvg", "PyQt6.QtPrintSupport",
    "PyQt6.QtPositioning", "PyQt6.QtSerialPort", "PyQt6.QtSensors", "PyQt6.QtSpatialAudio",
]

# Qt / MuPDF payload we never use.
DROP_FRAGMENTS = (
    "opengl32sw.dll", "Qt6Pdf", "Qt6Quick", "Qt6Qml", "Qt6Svg", "Qt6OpenGL", "Qt6VirtualKeyboard",
    "Qt6Multimedia", "Qt6WebEngine", "Qt6Designer", "Qt6Sql", "Qt6Test", "Qt6Positioning",
    "d3dcompiler_47.dll", "\\translations\\", "/translations/", "pymupdf\\layout", "pymupdf/layout",
    "\\qml\\", "/qml/",
)


def keep(entry):
    name = entry[0] + "|" + (entry[1] or "")
    return not any(fragment.lower() in name.lower() for fragment in DROP_FRAGMENTS)


a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[("assets/icon.ico", "assets"), ("assets/icon.png", "assets")],
    hiddenimports=["PyQt6.QtNetwork"],
    hookspath=[],
    runtime_hooks=[],
    excludes=EXCLUDES,
    cipher=block_cipher,
    noarchive=False,
)
a.binaries = [b for b in a.binaries if keep(b)]
a.datas = [d for d in a.datas if keep(d)]

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

import os

if os.environ.get("DESLIB_ONEDIR") != "1":
    # single self-extracting exe (default: clean 3-file zip release)
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        name="Deslib",
        icon="assets/icon.ico",
        console=False,
        upx=False,
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="Deslib",
        icon="assets/icon.ico",
        console=False,
        upx=False,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=False,
        name="Deslib",
    )
