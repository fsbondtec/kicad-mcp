# Path Highlighting on the PCB

This guide explains how to highlight nets on the PCB layout.

## Overview

`highlight_pcb_path` plots the PCB's copper layers with `kicad-cli` into one SVG file, draws the tracks of the chosen nets over it in color and shows the result in the client's SVG viewer. This shows how a path from the schematic runs on the actual layout.

- Only the outer copper layers `F.Cu` and `B.Cu` are plotted; tracks on inner layers are not drawn.
- The SVG is written as `<project>_pcb.svg` into the project's `CAM\` folder, or into the project folder if there is no `CAM\` folder.
- Every call plots the PCB again, so an earlier highlight is replaced.

## Requirements

- `kicad-cli` (see the [Configuration Guide](configuration.md))
- A PCB file (`.kicad_pcb`) with the same name as the project
- An MCP client that displays MCP apps (e.g. Claude Desktop) for the viewer; other clients get the path of the SVG file and a summary

The viewer gets the SVG through the MCP connection (tool `get_svg`, callable only by the viewer) and shows it as an image; the server opens no network port. `get_svg` only returns `.svg` files in a KiCad project folder or its `CAM\` folder.

## MCP Tool

| Tool | Description |
|------|-------------|
| `highlight_pcb_path(project_path, path_nets, svg_stroke_color="#FF1493", svg_stroke_width=2.0)` | Highlights the nets in `path_nets` (net names) on the PCB |

The result lists the nets that were highlighted, nets that were not found, nets that exist but have no tracks, and net names that were matched to their full hierarchical name (e.g. `SDA` → `/Sensor/SDA`, only if exactly one net has that name).

## Example Prompts

```
Highlight the 3V3 supply on the PCB of my sensor board.
```

```
Find the path from J1 to U3 in the schematic and highlight its nets on the PCB in blue.
```

For the second prompt the assistant first finds the path with the [schematic analysis](analysis_guide.md) tools and then passes the nets on the path to `highlight_pcb_path`. You can choose the color and the line width.
