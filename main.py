#!/usr/bin/env python3
"""
KiCad MCP Server entry point (also the PyInstaller entry script).
Settings come from kicad-mcp.json, see kicad_mcp/config.py.

    kicad-mcp.exe               start the MCP server (stdio)
    kicad-mcp.exe --update-db   rebuild the datasheet index (RAG) and exit
    kicad-mcp.exe connect       register the server in installed AI clients (see kicad_mcp/connect.py)
    kicad-mcp.exe disconnect    remove it from them again
    kicad-mcp.exe config KEY=VALUE   set a value in kicad-mcp.json (see kicad_mcp/config.py)
"""
import multiprocessing
import sys

if __name__ == "__main__":
    # a frozen exe would otherwise start a second server for any spawned subprocess
    multiprocessing.freeze_support()

    if len(sys.argv) > 1 and sys.argv[1] in ("connect", "disconnect", "config"):
        if sys.argv[1] == "config":
            from kicad_mcp.config import cli
        else:
            from kicad_mcp.connect import cli

        sys.exit(cli(sys.argv[1:]))

    if "--update-db" in sys.argv:
        from kicad_mcp.utils import db_status

        lock = db_status.acquire_lock(wait=5)
        if lock is None:
            print("A datasheet index build is already running.", file=sys.stderr)
            sys.exit(1)
        db_status.mark_started()
        from kicad_mcp.utils.update_db import run_update

        sys.exit(run_update(lock))

    from kicad_mcp.server import main

    main()
