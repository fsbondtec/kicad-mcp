"""Register kicad-mcp in the MCP config of installed AI clients (called by the installer).

    kicad-mcp.exe connect [--client NAME ...]      add/update the "kicad" entry
    kicad-mcp.exe disconnect [--client NAME ...]   remove it again
Without --client all detected clients are handled.
"""
import argparse
import glob
import json
import os
import shutil
import sys
import tempfile

SERVER_NAME = "kicad"
CLIENTS = ["claude-desktop", "claude-code", "cursor", "vscode"]


def _command() -> dict:
    """How a client starts the server"""
    if getattr(sys, "frozen", False):
        return {"command": sys.executable, "args": []}
    main_py = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
    return {"command": sys.executable, "args": [main_py]}


def _targets() -> list[tuple[str, str, str, str, dict]]:
    """(client, folder that marks it as installed, config file, servers key, extra entry fields)."""
    home = os.path.expanduser("~")
    appdata = os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
    localappdata = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")
    desktop = [os.path.join(appdata, "Claude")] + glob.glob(
        os.path.join(localappdata, "Packages", "Claude_*", "LocalCache", "Roaming", "Claude")
    )
    targets = [
        ("claude-desktop", d, os.path.join(d, "claude_desktop_config.json"), "mcpServers", {})
        for d in desktop
    ]
    targets += [
        ("claude-code", os.path.join(home, ".claude"), os.path.join(home, ".claude.json"),
         "mcpServers", {"type": "stdio"}),
        ("cursor", os.path.join(home, ".cursor"), os.path.join(home, ".cursor", "mcp.json"),
         "mcpServers", {}),
        ("vscode", os.path.join(appdata, "Code", "User"),
         os.path.join(appdata, "Code", "User", "mcp.json"), "servers", {"type": "stdio"}),
    ]
    return targets


def _update(path: str, key: str, entry: dict | None) -> str:
    """Set (entry) or remove (None) our server in one config file and keep everything else."""
    data = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        data = json.loads(text) if text.strip() else {} 
        shutil.copy2(path, path + ".bak")
    servers = data.setdefault(key, {})
    if entry is None:
        if servers.pop(SERVER_NAME, None) is None:
            return "not registered"
    else:
        servers[SERVER_NAME] = entry
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)
    return "removed" if entry is None else "registered"


def cli(argv: list[str]) -> int:
    """Entry point for connect/disconnect, prints one line per client, returns the exit code."""
    parser = argparse.ArgumentParser(prog="kicad-mcp")
    parser.add_argument("action", choices=["connect", "disconnect"])
    parser.add_argument("--client", action="append", choices=CLIENTS)
    args = parser.parse_args(argv)

    failed = False
    for client, marker, path, key, extra in _targets():
        if args.client and client not in args.client:
            continue
        if not args.client and not os.path.isdir(marker):
            continue  # client not installed
        entry = {**extra, **_command()} if args.action == "connect" else None
        try:
            result = _update(path, key, entry)
        except (OSError, ValueError, AttributeError) as e:
            result, failed = f"error: {e}", True
        print(f"{client:15} {result}  ({path})")
    return 1 if failed else 0
