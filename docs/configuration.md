# Configuration Guide

This guide explains how to configure the KiCad MCP Server.

## The configuration file `kicad-mcp.json`

All settings are stored in `kicad-mcp.json`:

- **Installed exe**: next to `kicad-mcp.exe`, by default `%LOCALAPPDATA%\Programs\kicad-mcp\kicad-mcp.json`. Open it from the start menu with *KiCad MCP > Edit configuration*.
- **Source checkout**: in the repository folder, next to `main.py`.
- **Claude Desktop extension (MCPB)**: `%USERPROFILE%\.kicad-mcp\kicad-mcp.json`, outside the extension folder so it survives updates. 
- **Somewhere else**: set the environment variable `KICAD_MCP_CONFIG` to the full path of the file (`%VARS%` are expanded, a missing folder is created).

The file is created with default values when the server starts for the first time. The installer writes the projects folder and the KiCad installation you chose into it. Restart your MCP client after changing the file, the server reads it only at startup.

## Settings

| Setting | Description | Default |
|---------|-------------|---------|
| `KICAD_USER_DIR` | Main folder with your KiCad projects, searched with all subfolders | `~/Documents/KiCad`, or `~/KiCad` if only that folder exists |
| `SEARCH_PATHS` | Additional project folders, as a JSON list | `[]` |
| `EXTENSION_PROJECT_DIR` | Claude Desktop extension only: the project folder chosen in the extension settings, searched in addition. Overwritten at every start of the extension, so change it in Claude, not here | not set |
| `KICAD_APP_PATH` | KiCad installation. Its `kicad-cli` runs all exports and DRC checks, its ngspice library and XSPICE code models (`lib/ngspice`) run the SPICE simulation. Empty = on Windows the newest KiCad under `C:\Program Files\KiCad` is used (stable versions before nightly builds) | `""` |
| `DATA_DIR` | Downloaded datasheets and their converted text | `data` |
| `RAG_CACHE_DIR` | Datasheet search index | `rag_cache` |
| `LOG_FILE` | Additional log file, overwritten at every start. Empty = messages go only to the client's log | `""` |

Path rules:
- `DATA_DIR`, `RAG_CACHE_DIR` and `LOG_FILE` may be relative; they are relative to the folder of `kicad-mcp.json`.
- Use absolute paths for `KICAD_USER_DIR`, `SEARCH_PATHS` and `KICAD_APP_PATH`. `~` for the user folder works in `KICAD_USER_DIR` and `SEARCH_PATHS`, not in `KICAD_APP_PATH`.

Example:

```json
{
  "KICAD_APP_PATH": "C:/Program Files/KiCad/9.0",
  "KICAD_USER_DIR": "C:/Users/me/Documents/KiCad",
  "SEARCH_PATHS": ["D:/Electronics", "~/Projects/PCB"],
  "DATA_DIR": "data",
  "RAG_CACHE_DIR": "rag_cache",
  "LOG_FILE": "kicad-mcp.log"
}
```

### Setting values from the command line

`config KEY=VALUE` changes single values (the installer uses the same command):

```powershell
& "$env:LOCALAPPDATA\Programs\kicad-mcp\kicad-mcp.exe" config "KICAD_APP_PATH=C:/Program Files/KiCad/9.0"
```

From a source checkout: `python main.py config KEY=VALUE`. `config` writes every value as text, so edit `SEARCH_PATHS` (a list) in the file itself.

## Environment variables

| Variable | Description |
|----------|-------------|
| `KICAD_MCP_CONFIG` | Full path of the configuration file to use instead of `kicad-mcp.json` next to the exe |
| `KICAD_SEARCH_PATHS` | Comma-separated list of additional project folders, added to `SEARCH_PATHS` |

Both can be set in the client configuration (see below) or in Windows. A `.env` file is not read.

## Project discovery

The server searches for KiCad projects (`.kicad_pro` files) recursively in:

1. `KICAD_USER_DIR`
2. `SEARCH_PATHS`, `EXTENSION_PROJECT_DIR` (Claude Desktop extension) 
3. Common project folders, if they exist: `~/Documents/PCB`, `~/PCB`, `~/Electronics`, `~/Projects/Electronics`, `~/Projects/PCB`, `~/Projects/KiCad`

## Client configuration

### Automatic

The installer registers the server in the clients you select. Afterwards, or for the portable version or a source checkout, use `connect`:

```powershell
kicad-mcp.exe connect                          # all detected clients
kicad-mcp.exe connect --client claude-desktop  # only one: claude-desktop, claude-code, cursor, vscode
kicad-mcp.exe disconnect                       # remove the entry again
```

From a source checkout run `python main.py connect` with the Python of your environment (e.g. `uv run python main.py connect`); the entry then starts `main.py` with that interpreter.

`connect` adds or replaces the entry `kicad` and keeps everything else in the file; the previous file is saved as `.bak`. It writes to:

| Client | File |
|--------|------|
| Claude Desktop | `%APPDATA%\Claude\claude_desktop_config.json` (Microsoft Store version: below `%LOCALAPPDATA%\Packages\Claude_*`) |
| Claude Code | `~\.claude.json` |
| Cursor | `~\.cursor\mcp.json` |
| VS Code | `%APPDATA%\Code\User\mcp.json` |

### Manual

For Claude Desktop (*Settings > Developer > Edit Config*), installed exe:

```json
{
    "mcpServers": {
        "kicad": {
            "command": "C:/Users/me/AppData/Local/Programs/kicad-mcp/kicad-mcp.exe",
            "args": []
        }
    }
}
```

Source checkout:

```json
{
    "mcpServers": {
        "kicad": {
            "command": "C:/path/to/kicad-mcp/.venv/Scripts/python.exe",
            "args": ["C:/path/to/kicad-mcp/main.py"]
        }
    }
}
```

Environment variables go into an `env` block of the entry:

```json
"kicad": {
    "command": "C:/Users/me/AppData/Local/Programs/kicad-mcp/kicad-mcp.exe",
    "args": [],
    "env": {
        "KICAD_SEARCH_PATHS": "D:/pcb,D:/Electronics"
    }
}
```

## Data stored by the server

| What | Where |
|------|-------|
| Configuration | `kicad-mcp.json` |
| Datasheets and search index | `DATA_DIR`, `RAG_CACHE_DIR` (rebuild with *Update datasheet database* or `kicad-mcp.exe --update-db`) |
| DRC history | `drc_history\` next to `kicad-mcp.json` |

On uninstall you are asked whether the configuration, the datasheet data and the DRC history should be deleted.

## Other platforms

The installer and the SPICE simulation are Windows only. From a source checkout the other features also run on macOS and Linux; there `KICAD_APP_PATH` defaults to `/Applications/KiCad/KiCad.app` (macOS) or `/usr/share/kicad` (Linux) and is not detected automatically, and on Linux `KICAD_USER_DIR` defaults to `~/KiCad`.

## Checking the configuration

At startup the server logs which KiCad installation and `kicad-cli` it uses, or a warning with the path of the configuration file if `kicad-cli` was not found. See the client's log (Claude Desktop: `%LOCALAPPDATA%\Claude\Logs\mcp-server-kicad.log`, older versions: `%APPDATA%\Claude\logs\`) or set `LOG_FILE`.
