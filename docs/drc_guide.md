# Design Rule Check (DRC) Guide

This guide explains how to use the Design Rule Check (DRC) features of the KiCad MCP Server.

## Overview

The DRC functionality allows you to:

1. Run DRC checks on your KiCad PCB designs
2. Get detailed reports of violations
3. Track your progress over time as you fix issues
4. Compare current results with previous checks

The checks run with `kicad-cli`, so KiCad does not need to be open.

## Prerequisites

- KiCad 9.0 or newer
- `kicad-cli` of the installation set by `KICAD_APP_PATH` (or else the one on the system `PATH`), see the [Configuration Guide](configuration.md)
- A PCB file (`.kicad_pcb`) next to the project file

## MCP Tools and Resources

| Tool / Resource | Description |
|-----------------|-------------|
| `run_drc_check(project_path)` | Runs the DRC on the project's PCB and stores the result in the DRC history |
| `get_drc_history_tool(project_path)` | All stored DRC runs of the project with the trend |
| `kicad://drc/{project_path}` (resource) | Report of the current DRC: summary, categories, details, recommendations |
| `kicad://drc/history/{project_path}` (resource) | History report: trend, all runs, progress since the first check |

The history is stored in `drc_history\` next to `kicad-mcp.json` (installer: `%LOCALAPPDATA%\Programs\kicad-mcp\drc_history\`, MCPB extension: `%USERPROFILE%\.kicad-mcp\drc_history\`). On uninstall you are asked whether it should be deleted.

## Using DRC Features

### Running a DRC Check

```
Please run a DRC check on my power supply project.
```

The assistant finds the project and calls `run_drc_check`. The tool:
- Runs the DRC with `kicad-cli`
- Returns the violations, grouped by category
- Saves the result in the DRC history
- Compares it with the previous run, if there is one

### Viewing DRC Reports

```
Show me the DRC report for my power supply project.
```

This shows the total number of violations, the violations by category with their locations, and recommendations for common issues.

```
Show me the DRC history of my power supply project.
```

This shows the trend over time, a table of all runs and how many violations were fixed since the first check.

## Understanding DRC Results

Common DRC violation categories:

| Category | Description | Common Fixes |
|----------|-------------|--------------|
| Clearance | Items are too close together | Increase spacing, reroute traces |
| Track Width | Traces are too narrow | Increase trace width, reconsider current requirements |
| Annular Ring | Via rings are too small | Increase via size, adjust PCB manufacturing settings |
| Drill Size | Holes are too small | Increase drill diameter, check manufacturing capabilities |
| Silkscreen | Silkscreen conflicts with pads | Adjust silkscreen position, resize text |
| Courtyard | Component courtyards overlap | Adjust component placement |

### Working Together with KiCad

1. Run the DRC through the assistant to get an overview and track progress
2. Use KiCad's built-in DRC for interactive fixes (it highlights the exact location in the editor)
3. Run the DRC through the assistant again to verify the fixes and update the history

## Troubleshooting

If the DRC check fails:

1. Check that the project contains a PCB file (`.kicad_pcb`) with the same name as the project
2. Open the PCB in KiCad to make sure the file is valid
3. Check that `kicad-cli` is found, see [kicad-cli Not Found](troubleshooting.md#kicad-cli-not-found)

The server log shows more details, see the [Troubleshooting Guide](troubleshooting.md).
