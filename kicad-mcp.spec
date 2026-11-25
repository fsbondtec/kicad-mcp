# PyInstaller spec for the KiCad MCP server (onedir build).
#
# Build in the repo folder with the server venv (not `uv run`):
#   "%USERPROFILE%\.venv\kicad-mcp\Scripts\python.exe" -m PyInstaller kicad-mcp.spec --noconfirm
#
# Output: dist\kicad-mcp\ with kicad-mcp.exe, _internal\ and update_db.bat.
# On first start the exe creates kicad-mcp.json (paths); update_db.bat builds data\ and
# rag_cache\ from the datasheets of the user's own KiCad projects.

import os

from PyInstaller.utils.hooks import collect_all, collect_data_files

# PySpice: data files only (logging yaml, ngspice cffi header), collect_all fails on PySpice.Unit
datas = collect_data_files("PySpice")
# pymupdf.layout (used by pymupdf4llm) ships onnx models as data files
datas += collect_data_files("pymupdf")
binaries = []
hiddenimports = ["_cffi_backend", "pymupdf.layout", "onnxruntime"]
# packages with data files / dynamic imports that the static analysis misses
for pkg in ["fastmcp", "mcp", "prefab_ui", "sentence_transformers", "einops", "pymupdf4llm"]:
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["main.py"],
    datas=datas,
    binaries=binaries,
    hiddenimports=hiddenimports,
    excludes=["tkinter", "pytest", "IPython", "matplotlib"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="kicad-mcp",
    console=True,  
)
coll = COLLECT(exe, a.binaries, a.datas, name="kicad-mcp")

# double-click helper for the user: rebuild the datasheet index
with open(os.path.join(DISTPATH, "kicad-mcp", "update_db.bat"), "w") as f:
    f.write('@echo off\r\n"%~dp0kicad-mcp.exe" --update-db\r\npause\r\n')
