# KiCad MCP Server

[![MCPAmpel](https://img.shields.io/endpoint?url=https://mcpampel.com/badge/fsbondtec/kicad-mcp.json)](https://mcpampel.com/repo/fsbondtec/kicad-mcp)

A Model Context Protocol (MCP) server for KiCad. It lets an AI assistant find and analyze your KiCad projects, run DRC checks, trace and highlight circuit paths, search component datasheets with a RAG pipeline and simulate circuit blocks with SPICE. It works with Claude Desktop, Claude Code, Cursor, VS Code and **any other MCP-compliant client**.

## Table of Contents

- [Installation](#installation)
- [Configuration](#configuration)
- [Feature Highlights](#feature-highlights)
- [Tools and Resources](#tools-and-resources)
- [Natural Language Interaction](#natural-language-interaction)
- [Documentation](#documentation)
- [Understanding MCP Components](#understanding-mcp-components)
- [Build from Source](#build-from-source)
- [Releases](#releases)
- [Development Guide](#development-guide)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## Installation

The server is shipped as a standalone Windows program, Python is not needed.

### Prerequisites

- Windows 10 or 11
- KiCad 9.0 or higher (its `kicad-cli` and, for the SPICE simulation, its ngspice library are used)
- An MCP client, e.g. Claude Desktop (the SPICE simulation form and the SVG viewer need a client that displays MCP apps)

### Install

1. Download `kicad-mcp-setup-<version>.exe` from the [latest release](https://github.com/fsbondtec/kicad-mcp/releases/latest).
2. Close your AI assistants (Claude Desktop, Claude Code, Cursor, VS Code) and run the installer. No admin rights are needed, it installs to `%LOCALAPPDATA%\Programs\kicad-mcp`.
3. Follow the installer:
   - **KiCad projects folder**: the server searches this folder and all its subfolders for KiCad projects.
   - **KiCad installation**: the newest installed KiCad is preselected; the folder must contain `bin\kicad-cli.exe`.
   - **Register in AI assistants**: the installer adds the server to the MCP configuration of the selected clients.
   - **Datasheet database** (optional, last page): builds the index for the datasheet search. It takes several minutes to hours, depending on the number of datasheets, and needs internet, but you can also run it later.
4. Restart your AI assistant. The server shows up as `kicad`.

The start menu folder **KiCad MCP** contains:
- **Edit configuration**: opens `kicad-mcp.json`, see [Configuration](#configuration)
- **Update datasheet database**: rebuilds the datasheet index, e.g. after adding new projects or parts
- **Uninstall KiCad MCP**

### Update and uninstall

- **Update**: run the installer of the new version. Your configuration and datasheet database are kept, so the folder pages are skipped.
- **Uninstall**: via the start menu or Windows *Settings > Apps*. You are asked whether the configuration, the datasheet database and the DRC history should be deleted as well.

### Portable version

Each release also contains `kicad-mcp-<version>-portable.zip` with the same program files. Unzip it to a writable folder and register the server yourself:

```powershell
.\kicad-mcp.exe connect
```

`kicad-mcp.json` is created with default values on the first start. `kicad-mcp.exe disconnect` removes the registration again.

### Claude Desktop extension (MCPB)

Each release also contains `kicad-mcp-<version>.mcpb`, the same program as a Claude Desktop extension. It is also listed in the [official MCP Registry](https://registry.modelcontextprotocol.io/) as `io.github.fsbondtec/kicad-mcp`.

1. Download `kicad-mcp-<version>.mcpb` from the [latest release](https://github.com/fsbondtec/kicad-mcp/releases/latest).
2. Open it with a double click or drag it into Claude Desktop (*Settings > Extensions*). Optionally choose an additional KiCad project folder; projects in `Documents\KiCad` are found without it.
3. Build the datasheet database by asking Claude to run the `update_datasheet_db` tool. It runs in the background, needs internet and takes several minutes to hours, depending on the number of datasheets; ask for its status in between.

Claude Desktop installs and updates the extension itself. Configuration, datasheet database and DRC history are kept outside the extension in `%USERPROFILE%\.kicad-mcp`, so they survive updates. 

## Configuration

The settings are stored in `kicad-mcp.json` next to `kicad-mcp.exe` (MCPB extension: `%USERPROFILE%\.kicad-mcp\kicad-mcp.json`). The file is created with default values on the first start. Restart your AI assistant after changing it.

| Setting | Description | Default |
|---------|-------------|---------|
| `KICAD_USER_DIR` | Folder searched (with subfolders) for KiCad projects | `~\Documents\KiCad`, or `~\KiCad` if only that folder exists |
| `SEARCH_PATHS` | Additional project folders, as a JSON list | `[]` |
| `KICAD_APP_PATH` | KiCad installation whose `kicad-cli` and ngspice are used; empty = detect the newest installed KiCad | `""` |
| `DATA_DIR` | Downloaded datasheets and their converted text | `data` |
| `RAG_CACHE_DIR` | Datasheet search index | `rag_cache` |
| `LOG_FILE` | Additional log file; empty = log only to the client's log | `""` |

Relative paths in `DATA_DIR`, `RAG_CACHE_DIR` and `LOG_FILE` are relative to the folder of `kicad-mcp.json`. Use absolute paths for the project folders (`~` for the user folder works there) and for `KICAD_APP_PATH`. Example:

```json
{
  "KICAD_APP_PATH": "C:/Program Files/KiCad/9.0",
  "KICAD_USER_DIR": "C:/Users/me/Documents/KiCad",
  "SEARCH_PATHS": ["D:/Electronics"],
  "DATA_DIR": "data",
  "RAG_CACHE_DIR": "rag_cache",
  "LOG_FILE": ""
}
```

Single values can also be set from the command line:

```powershell
.\kicad-mcp.exe config "KICAD_APP_PATH=C:/Program Files/KiCad/9.0"
```

Environment variables:

| Variable | Description |
|----------|-------------|
| `KICAD_MCP_CONFIG` | Use a different config file instead of `kicad-mcp.json` next to the exe; `%VARS%` are expanded, the folder is created if missing |
| `KICAD_SEARCH_PATHS` | Comma-separated list of additional project folders, added to `SEARCH_PATHS` |

See [Configuration Guide](docs/configuration.md) for more details.

## Feature Highlights

- **Project Management**: Find, inspect and open your KiCad projects
  - *Example:* "Show me all my KiCad projects" → Lists every project in the configured folders

- **Schematic Analysis**: Read the schematic as a connection graph, find paths between components and the sub-circuit around a component
  - *Example:* "What components are connected to the MCU in my Arduino shield?" → Shows the parts around the microcontroller

- **Design Rule Checking**: Run DRC checks with `kicad-cli` and track your progress over time
  - *Example:* "Run DRC on my power supply board and compare it with the last check" → Shows which violations were fixed

- **Datasheet Search (RAG)**: Indexes the datasheets linked in your schematics and lets the assistant answer technical questions about your components
  - *Example:* "What is the I2C address of U3?" → Searches the indexed datasheet and returns the relevant section

- **Path Highlighting in Schematic and PCB**: Plots the schematic or the PCB copper layers to SVG with `kicad-cli` and highlights a path in them
  - *Example:* "Highlight the path from the input connector to U1 in the schematic and on the PCB" → Shows the highlighted SVGs in the client

- **SPICE Simulation of a Circuit Block**: Cut a block out of the schematic around seed components and simulate it with KiCad's ngspice (`.op`, `.ac`, `.tran`), set up in an interactive form
  - *Example:* "Simulate the RC filter around R1 and tell me its cut-off frequency" → Opens the simulation form; after you set the input source, shows the pass band, node voltages and a diagram

For more examples, see the [guides](#documentation).

## Tools and Resources

| Tool | What it does |
|------|--------------|
| `list_projects` | Lists all KiCad projects in the configured folders |
| `get_project_structure` | Lists the files of a project (schematic, PCB, netlist, ...) |
| `open_kicad_project` | Opens a project in the KiCad project manager |
| `get_netGraph` | Returns the schematic's connection graph (components, nets, power nets) |
| `get_circuit_path` | Finds the shortest path between two components |
| `analyze_functional_block` | Returns the components within a number of hops around a component |
| `get_circuit_path_with_wires` | Finds a path between two components and highlights its wires in the schematic SVGs |
| `highlight_pcb_path` | Highlights a list of nets in an SVG of the PCB copper layers |
| `run_drc_check` | Runs a DRC with `kicad-cli` and stores the result in the DRC history |
| `get_drc_history_tool` | Returns the DRC history of a project |
| `search_datasheets` | Semantic search in the indexed datasheets |
| `read_local_image` | Loads an image extracted from a datasheet (pinouts, diagrams) |
| `update_datasheet_db` | Builds or updates the datasheet index in a separate background process; `action="status"` reports the progress |
| `open_spice_simulation` | Grows a block from seed components and opens the SPICE simulation form |
| `run_simulation` | Runs the simulation; called by the form's *Simulate* button |
| `get_svg` | Returns an SVG of a KiCad project folder to the SVG viewer; only the viewer calls it |

| Resource | Content |
|----------|---------|
| `kicad://project/{project_path}` | Files and settings of a project |
| `kicad://schematic/{schematic_path}` | Components of a schematic |
| `kicad://drc/{project_path}` | Current DRC report |
| `kicad://drc/history/{project_path}` | DRC history with trend |

**Files written by the server:** the path highlighting tools write SVG files into the project folder (the PCB SVG into `CAM\` if that folder exists) and overwrite them on the next call. DRC results are stored in `drc_history\` next to `kicad-mcp.json`, datasheets and the search index in `DATA_DIR` and `RAG_CACHE_DIR`. Nothing else in your projects is changed. The server opens no network port; the SVG viewer gets the images through the MCP connection.

## Natural Language Interaction

While our documentation often shows examples like:

```
Show me the DRC report for C:/Users/me/Documents/KiCad/my_project/my_project.kicad_pro
```

You don't need to type the full path to your files! The LLM can understand more natural language requests.

For example, instead of the formal command above, you can simply ask:

```
Can you check if there are any design rule violations in my Arduino shield project?
```

The LLM will understand your intent and request the relevant information from the KiCad MCP Server. If it needs clarification about which project you're referring to, it will ask.

## Documentation

Detailed documentation for each feature is available in the `docs/` directory:

- [Project Management](docs/project_guide.md)
- [Schematic Analysis](docs/analysis_guide.md)
- [Design Rule Checking (DRC)](docs/drc_guide.md)
- [Path Highlighting on the PCB](docs/visualize_path.md)
- [Path Highlighting in the Schematic](docs/visualize_path_schematic.md)
- [Datasheet Search (RAG)](docs/rag_guide.md)
- [SPICE Simulation](docs/spice_guide.md)
- [Configuration](docs/configuration.md), [Troubleshooting](docs/troubleshooting.md), [Development](docs/development.md)

## Understanding MCP Components

The Model Context Protocol (MCP) defines three primary ways to provide capabilities:

**Resources** are read-only data sources that LLMs can reference:
- Similar to GET endpoints in REST APIs
- Provide data without performing significant computation
- Example: `kicad://project/{project_path}` returns details about a specific KiCad project

**Tools** are functions that perform actions or computations:
- Similar to POST/PUT endpoints in REST APIs
- Can have side effects (like opening applications or generating files)
- Typically invoked directly by the LLM (with user approval)
- Example: `open_kicad_project(project_path)` launches KiCad with a specific project

**Prompts** are reusable templates for common interactions:
- Pre-defined conversation starters or instructions
- Invoked by user choice (typically from a menu)
- This server currently provides no prompts

For more information, read the [MCP docs](https://modelcontextprotocol.io/docs/concepts/architecture).

## Build from Source

For development, or to run the server from Python instead of the installer.

### Prerequisites

- Windows, KiCad 9.0 or higher
- Python 3.11 (pinned in `.python-version`)
- [uv](https://docs.astral.sh/uv/) 0.8.0 or higher **or** Miniconda/Anaconda

### 1. Set up the Python environment

```powershell
git clone https://github.com/fsbondtec/kicad-mcp.git
cd kicad-mcp
```

**Option A: uv (recommended)** — installs the exact versions from `uv.lock`, the same ones the release build uses.

```powershell
# create .venv and install all dependencies including the dev tools
uv sync

# run all tests (tests that need KiCad are skipped if kicad-cli is not found)
uv run pytest tests/ -v

# start the server
uv run kicad-mcp
```

After changing dependencies in `pyproject.toml`, run `uv lock` and commit `uv.lock` together with it.

**Option B: conda** — uses `environment.yml`, without the exact versions of `uv.lock`.

```powershell
conda env create -f environment.yml
conda activate kicad-mcp
pip install -e .
pytest tests/ -v
kicad-mcp
```

### 2. Register the server in your MCP client

Register the server in all detected clients (Claude Desktop, Claude Code, Cursor, VS Code); the entry starts `main.py` with the Python of your environment:

```powershell
uv run python main.py connect    # with conda: python main.py connect
```

To do it by hand, e.g. in Claude Desktop under *Settings > Developer > Edit Config* (`%APPDATA%\Claude\claude_desktop_config.json`):

```json
{
    "mcpServers": {
        "kicad": {
            "command": "C:/ABSOLUTE/PATH/TO/kicad-mcp/.venv/Scripts/python.exe",
            "args": ["C:/ABSOLUTE/PATH/TO/kicad-mcp/main.py"]
        }
    }
}
```

Then restart the client. The settings are read from `kicad-mcp.json` in the repository folder, see [Configuration](#configuration).

### 3. Build the exe and the installer locally

```powershell
# exe (output: dist\kicad-mcp\)
uv sync --group build
uv run python -m PyInstaller kicad-mcp.spec --noconfirm

# installer (needs NSIS, output: dist\kicad-mcp-setup-<VERSION>.exe)
& "C:\Program Files (x86)\NSIS\makensis.exe" /DVERSION=0.1.0 installer.nsi
```

## Releases

The exe and the installer are built by GitHub Actions ([.github/workflows/release.yml](.github/workflows/release.yml)) on a Windows runner, with the exact dependency versions from `uv.lock`:

- **Version tag** (`v*`): builds the exe, the installer, the portable zip and the MCPB bundle and publishes them as a GitHub release.

  ```powershell
  git tag v0.2.0
  git push origin v0.2.0
  ```

  For final versions (`v1.2.3`, no `-` in the tag) the workflow then publishes [server.json](server.json) to the official MCP Registry: it fills in version, download URL and SHA-256 of the `.mcpb` and logs in via GitHub OIDC (no secret needed). Pre-release tags like `v1.2.3-rc1` get a GitHub release but are not published to the registry. A registry version cannot be published twice, a broken release needs a new version.

- **Manual run** (*Actions > Release > Run workflow*): builds only, the installer, the portable zip and the `.mcpb` can be downloaded from the run's *Artifacts* for 7 days. Run it from a branch, not from a tag, otherwise the release and the registry entry are created.

The MCPB bundle is `dist\kicad-mcp\` in a `server\` folder plus [mcpb/manifest.json](mcpb/manifest.json). The version comes only from the tag: the workflow writes it into `__version__` in `kicad_mcp/__init__.py` (which `pyproject.toml` reads), `manifest.json` and `server.json` before the build. In the repository these hold the placeholders `0.0.0.dev0` and `0.0.0`, nothing has to be changed by hand.

## Development Guide

### Project Structure

```
kicad-mcp/
├── README.md
├── main.py                         # Entry point (server, connect, config, --update-db)
├── pyproject.toml / uv.lock        # Python dependencies (uv), exact versions in uv.lock
├── environment.yml                 # Python dependencies (conda)
├── kicad-mcp.spec                  # PyInstaller build of the exe
├── installer.nsi                   # NSIS installer
├── mcpb/manifest.json              # Manifest of the Claude Desktop extension (MCPB)
├── server.json                     # Entry for the official MCP Registry
├── .github/workflows/release.yml   # Release build (exe + installer + MCPB, registry publish)
├── kicad_mcp/                      # Main package
│   ├── server.py                   # MCP server setup
│   ├── config.py                   # Settings from kicad-mcp.json
│   ├── connect.py                  # Register the server in MCP clients
│   ├── context.py                  # Lifespan management and shared context
│   ├── resources/                  # Resource handlers
│   ├── tools/                      # Tool handlers
│   ├── prompts/                    # Prompt templates (none yet)
│   └── utils/                      # Utility functions (spice/: SPICE simulation)
├── docs/                           # Documentation
└── tests/                          # Unit tests
```

### Adding New Features

1. Identify the category for your feature (resource, tool, or prompt)
2. Add your implementation to the appropriate module
3. Register your feature in the corresponding register function
4. Add tests in `tests/` and run them

See [Development Guide](docs/development.md) for more details.

## Troubleshooting

1. **Server does not appear in the MCP client**
   - Restart the client completely (for Claude Desktop also quit it from the system tray).
   - Check the `kicad` entry in the client's configuration file; register it again with `kicad-mcp.exe connect`.

2. **Server starts and closes again, or tools fail**
   - Check the client's log, for Claude Desktop `%LOCALAPPDATA%\Claude\Logs\mcp-server-kicad.log` (older versions: `%APPDATA%\Claude\logs\`). The server writes its messages there.
   - The server answers within a few seconds; the datasheet search is loaded in the background afterwards. If `search_datasheets` reports that it is still loading, ask again a little later.
   - For a log file of its own, set `LOG_FILE` in `kicad-mcp.json`, e.g. `"kicad-mcp.log"`.

3. **"kicad-cli not found"** or **"Failed to load schematic"**
   - Set `KICAD_APP_PATH` in `kicad-mcp.json` to your KiCad installation, e.g. `C:/Program Files/KiCad/9.0`. The folder must contain `bin\kicad-cli.exe`.
   - A project saved with a newer KiCad (e.g. a nightly build) cannot be read by an older `kicad-cli`: point `KICAD_APP_PATH` to the version you edit the project with.

4. **Projects are not found**
   - Check `KICAD_USER_DIR` and `SEARCH_PATHS` in `kicad-mcp.json`.

5. **Installer: "kicad-mcp.exe is still running"**
   - An AI client still runs the server. Close Claude Desktop, Claude Code, Cursor and VS Code, then click *Retry*.

See [Troubleshooting Guide](docs/troubleshooting.md) for more details. If you're still stuck, please open a GitHub issue.

## License

Copyright (c) 2025-2026 F&S Bondtec. Released under the [MIT license](LICENSE).

This project started as a fork of [lamaalrajih/kicad-mcp](https://github.com/lamaalrajih/kicad-mcp) by Lama Al Rajih and has since been largely rewritten and extended (SPICE simulation, standalone build, installer, ...). Parts of the original code remain, so the original copyright notice is kept in [LICENSE](LICENSE) as required by the MIT license.
