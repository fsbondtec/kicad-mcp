# Troubleshooting Guide

This guide helps you troubleshoot common issues with the KiCad MCP Server.

## Installation Issues

### "kicad-mcp.exe is still running"

**Problem:** The installer cannot replace the server while an AI client runs it.
**Solution:** Close Claude Desktop (also from the system tray), Claude Code, Cursor and VS Code, then click *Retry*.

### The installer does not ask for the projects folder and the KiCad installation

**Problem:** An earlier installation left `kicad-mcp.json` in the installation folder, so the installer treats this as an update and keeps the configuration.
**Solution:** Change the paths in `kicad-mcp.json` (*KiCad MCP > Edit configuration* in the start menu), or delete the file before running the installer:

```powershell
Remove-Item "$env:LOCALAPPDATA\Programs\kicad-mcp\kicad-mcp.json"
```

### Windows SmartScreen warns about an unknown publisher

**Problem:** The installer is not code-signed.
**Solution:** Click *More info > Run anyway* if you downloaded it from the project's GitHub releases.

## Server Not Starting

**Symptoms:**
- The client shows the server as failed or disconnected
- The server starts and closes again after a few seconds

**What to do:**

1. **Read the log.** The server writes its messages and errors to the client's log, for Claude Desktop `%LOCALAPPDATA%\Claude\Logs\mcp-server-kicad.log` (older versions: `%APPDATA%\Claude\logs\`). For a log file of its own, set `LOG_FILE` in `kicad-mcp.json` (see [Configuration Guide](configuration.md)).

2. **Run the server by hand** to see errors directly. It waits for a client on stdin; stop it with Ctrl+C.
   ```powershell
   & "$env:LOCALAPPDATA\Programs\kicad-mcp\kicad-mcp.exe"
   ```
   From a source checkout: `uv run kicad-mcp`.

3. **`ModuleNotFoundError` / `ImportError` (source checkout)**
   - **Problem:** The environment does not match `uv.lock`, e.g. packages updated by hand
   - **Solution:** `uv sync` installs exactly the locked versions again. With conda: `conda env update -f environment.yml` and `pip install -e .`

4. **Python version (source checkout)**
   - **Problem:** The server needs Python 3.11 (`.python-version`); with other versions uv refuses to install or packages are missing
   - **Solution:** `uv python install 3.11`, then `uv sync`

5. **"Not ready after 60 seconds" / start takes long**
   - **Problem:** The server loads the datasheet search libraries at startup; this takes 20–60 seconds and about 2.5 GB of memory per instance. Claude Desktop starts two instances (chat and Cowork/Code). With little free memory the start takes longer or fails with `MemoryError`
   - **Solution:** Close other programs and MCP clients that run the server, then restart the client

6. **Permission errors**
   - **Problem:** `PermissionError` when writing `kicad-mcp.json`, `data` or `rag_cache`
   - **Solution:** The folder of `kicad-mcp.exe` must be writable. Install to the default folder below `%LOCALAPPDATA%`, not to `C:\Program Files`

## MCP Client Integration Issues

### Server Not Appearing in Client

1. **Not registered**
   - **Solution:** Register it again (see [Configuration Guide](configuration.md#client-configuration)):
     ```powershell
     & "$env:LOCALAPPDATA\Programs\kicad-mcp\kicad-mcp.exe" connect
     ```

2. **Wrong path in the client configuration**
   - **Problem:** The entry `kicad` points to an exe or `main.py` that no longer exists (e.g. after moving the installation or the repository)
   - **Solution:** Run `connect` again, or fix `command` and `args` by hand. Always use absolute paths

3. **Client needs a restart**
   - **Problem:** Changes to the client configuration or to `kicad-mcp.json` are not applied
   - **Solution:** Quit the client completely and start it again

## Working with KiCad

### kicad-cli Not Found

**Symptoms:** The log shows *"kicad-cli not found"* at startup; DRC, exports and the SPICE simulation fail.

**Solution:** Set `KICAD_APP_PATH` in `kicad-mcp.json` to your KiCad installation, e.g. `C:/Program Files/KiCad/9.0`, and restart the client. The folder must contain `bin\kicad-cli.exe`. If `KICAD_APP_PATH` is empty, the newest KiCad under `C:\Program Files\KiCad` is used; if that does not contain `kicad-cli`, the server tries the one on the system `PATH`.

### "Failed to load schematic" (kicad-cli code 3)

**Symptoms:** Analysis, path or SPICE tools fail with *"Netlist export failed: kicad-cli export (kicadsexpr) failed (code 3): Failed to load schematic"* (in German KiCad: *"Konnte Schaltplan nicht laden"*), while other projects work.

**Problem:** The project was saved with a newer KiCad than the one in `KICAD_APP_PATH`, e.g. with a nightly build (10.99) while the server uses 10.0. An older `kicad-cli` cannot read the newer file format. The installer preselects the newest stable version, not a nightly build.

**Solution:** Set `KICAD_APP_PATH` to the KiCad version you edit the project with and restart the client:
```powershell
& "$env:LOCALAPPDATA\Programs\kicad-mcp\kicad-mcp.exe" config "KICAD_APP_PATH=C:/Program Files/KiCad/10.99"
```

## Project Discovery Issues

### KiCad Projects Not Found

1. **Search path issues**
   - **Problem:** The server does not look in the right folders
   - **Solution:** Check `KICAD_USER_DIR` and add further folders to `SEARCH_PATHS` in `kicad-mcp.json`:
     ```json
     "SEARCH_PATHS": ["D:/pcb", "~/Electronics"]
     ```

2. **File extension issues**
   - **Problem:** Projects are not recognized
   - **Solution:** The server looks for `.kicad_pro` files; projects without one (e.g. only a schematic) are not listed

## Datasheet Search Issues

1. **"RAG index not found" or missing results**
   - **Problem:** The index has not been built yet, or new parts were added since
   - **Solution:** Run *KiCad MCP > Update datasheet database* from the start menu (or `kicad-mcp.exe --update-db`). It needs internet and takes several minutes to hours, depending on the number of datasheets

2. **A part's datasheet is missing**
   - **Problem:** The symbol has no datasheet URL in KiCad, or the download failed
   - **Solution:** Add a working URL in the symbol's *Datasheet* field and update the database again

## DRC and Export Feature Issues

### DRC Checks Failing

**Symptoms:**
- Error messages when running DRC checks
- Incomplete DRC results

**Possible Causes and Solutions:**

1. **KiCad CLI Tools Not Found**
   - **Problem:** Command-line tools not available
   - **Solution:** See [kicad-cli Not Found](#kicad-cli-not-found)

2. **PCB File Issues**
   - **Problem:** Invalid or corrupted PCB file
   - **Solution:** Verify the PCB file can be opened in KiCad

### Path Highlighting Issues

1. **"PCB SVG export failed. KiCad CLI could not export the PCB file."**
   - **Problem:** The project has no `.kicad_pcb` with the project's name (e.g. a schematic-only project), or `kicad-cli` cannot read it (see ["Failed to load schematic"](#failed-to-load-schematic-kicad-cli-code-3))
   - **Solution:** Check that the PCB file exists next to the `.kicad_pro`

2. **"SVG could not be loaded: ..." in the viewer**
   - **Problem:** The viewer gets the SVG through the tool `get_svg`, which only returns `.svg` files in a KiCad project folder or its `CAM\` folder
   - **Solution:** Run the highlight again; if the project was moved or deleted in between, the old SVG path is no longer valid

## SPICE Simulation Issues

See the [SPICE Simulation Guide](spice_guide.md) for how the simulation works. The messages below appear in the form's result or in Claude's answer.

1. **kicad-cli not found**
   - **Problem:** The KiCad installation in `KICAD_APP_PATH` does not exist (e.g. a different version is installed)
   - **Solution:** Set `KICAD_APP_PATH` in `kicad-mcp.json` to your KiCad installation and restart the client. The simulation uses the ngspice of exactly this installation

2. **No simulation model: U1**
   - **Problem:** A seed component has no SPICE model
   - **Solution:** Assign one in KiCad (*Symbol Properties → Simulation Model*) or start from another component

3. **No DC path to ground: ...**
   - **Problem:** The listed nodes have no DC connection to node 0, e.g. an `output` port behind a capacitor
   - **Solution:** Set that port to `load` (e.g. `R 1G`), or grow the block with more seeds

4. **no ground net (node 0) on the block**
   - **Problem:** No ground net was found or chosen
   - **Solution:** Pick the reference net in the form, or add a ground symbol to the circuit's reference net in KiCad

5. **net ... has no known name in the SPICE export**
   - **Problem:** KiCad renames nets with special characters in the SPICE export, and no resistor, capacitor or inductor on the net shows the new name
   - **Solution:** Give the net a label without special characters in KiCad

6. **MIF-ERROR - unable to find definition of model ...**
   - **Problem:** ngspice's XSPICE code models are not loaded (needed for `POLY` sources in many vendor opamp models and for digital parts). A warning *"Code models not loaded"* names the files and the reason
   - **Solution:** Check that `lib/ngspice/*.cm` exists in the KiCad installation and that its path contains no apostrophe

7. **Warnings starting with "Not taken over"**
   - **Problem:** Part of the schematic that affects the block was not taken into the simulation (a coupling to an inductor outside the block, initial conditions for nodes outside, a component written as schematic text)
   - **Solution:** Take it into account when you read the result, or grow the block so it includes the missing parts

8. **unrecognized parameter (...) - ignored**
   - **Problem:** A vendor model uses parameters that only PSpice knows
   - **Solution:** None needed: ngspice skips them and the result is valid; the message is shown as a warning

9. **ngspice was reloaded after this error**
   - **Problem:** A deck error (e.g. a broken model line) left ngspice in a state it cannot recover from
   - **Solution:** Fix the cause named in the errors; the next simulation runs normally. If you instead get *"ngspice could not be reloaded ..."*, restart the MCP client

## Still Having Issues?

1. Test the server directly with the MCP Inspector (needs Node.js):
   ```powershell
   npx @modelcontextprotocol/inspector "$env:LOCALAPPDATA\Programs\kicad-mcp\kicad-mcp.exe"
   ```
   From a source checkout: `npx @modelcontextprotocol/inspector uv run kicad-mcp`

2. Open an issue on [GitHub](https://github.com/fsbondtec/kicad-mcp/issues) with the error.