#!/usr/bin/env python3
"""
KiCad MCP Server entry point (also the PyInstaller entry script).
Settings come from kicad-mcp.json, see kicad_mcp/config.py.

    kicad-mcp.exe               start the MCP server (stdio)
    kicad-mcp.exe --update-db   rebuild the datasheet index (RAG) and exit
"""
import multiprocessing

if __name__ == "__main__":
    # a frozen exe would otherwise start a second server for any spawned subprocess
    multiprocessing.freeze_support()

    from kicad_mcp.server import main

    main()
