# Path Highlighting in the Schematic

This guide explains how to highlight the connection between two components in the schematic.

## Overview

`get_circuit_path_with_wires` finds the path between two components, plots every sheet of the schematic with `kicad-cli` to SVG, draws the wires of the path over it in color and shows the result in the client's SVG viewer.

- Paths across hierarchical sheets are followed over hierarchical labels; every sheet the path passes is shown.
- The SVG files are written into the project folder (one per sheet, named by `kicad-cli`).
- Every call plots the schematic again, so an earlier highlight is replaced.

## Requirements

- `kicad-cli` (see the [Configuration Guide](configuration.md))
- An MCP client that displays MCP apps (e.g. Claude Desktop) for the viewer; other clients get the paths of the SVG files and a summary

The viewer loads one sheet at a time through the MCP connection (tool `get_svg`, callable only by the viewer); the server opens no network port.

## MCP Tool

| Tool | Description |
|------|-------------|
| `get_circuit_path_with_wires(project_path, schematic_path, start_component, end_component, max_depth, ignore_power, svg_stroke_color="#FF4400", svg_stroke_width=1.0)` | Finds the path from `start_component` to `end_component` and highlights its wires |

`max_depth` limits the number of components on the path, `ignore_power` leaves out power nets such as `GND` (otherwise many paths go through ground). For paths across sheets, pass the project's root schematic as `schematic_path`.

## Example Prompts

```
Highlight the path from U1 to R2 in the schematic.
```

```
Show me in the schematic how the input connector J1 reaches the ADC, without power nets, in green.
```

You can choose the color and the line width. To highlight the same path on the PCB, see [Path Highlighting on the PCB](visualize_path.md).
