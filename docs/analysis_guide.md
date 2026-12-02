# Schematic Analysis Guide

This guide explains how the KiCad MCP Server analyzes your schematics.

## Overview

The server reads a schematic as a connection graph: components are nodes, nets connect them. With this graph the assistant can:

1. List the components of a schematic with values and connections
2. Find the components around a component, up to a chosen number of hops
3. Find the path between two components, with or without power nets
4. Answer questions about the circuit that build on these (e.g. "which parts belong to the voltage regulator?")

The graph is built from a `kicad-cli` netlist export. The first request on a schematic takes a few seconds; the result is cached and built again only after the schematic changed.

## MCP Tools and Resources

| Tool / Resource | Description |
|-----------------|-------------|
| `get_netGraph(project_path, schematic_path)` | The whole graph: components, connections and power nets |
| `analyze_functional_block(project_path, schematic_path, center_component, ignore_power, radius)` | All components within `radius` hops around `center_component` |
| `get_circuit_path(project_path, schematic_path, start_component, end_component, max_depth, ignore_power)` | Shortest path between two components, at most `max_depth` hops |
| `kicad://schematic/{schematic_path}` (resource) | Components of a schematic file |

`ignore_power` leaves out power nets such as `GND` or `+5V`; otherwise almost every pair of components is connected through ground. For paths across hierarchical sheets, pass the project's root schematic: the tools resolve the sheet connections themselves and point to the right sheet if a component is not found.

## Example Prompts

| Task | Example prompt |
|------|----------------|
| List components | `What components are in the schematic of my power supply project?` |
| Sub-circuit | `Which parts belong to the voltage regulator U2?` |
| Path | `How is the input connector J1 connected to the ADC U5?` |
| Review | `Review the power distribution in my motor driver schematic.` |
| Search | `Find all decoupling capacitors next to U1.` |

You don't need to type file paths: the assistant finds the project with `list_projects`. To highlight a path in the plotted schematic or PCB, see [Path Highlighting in the Schematic](visualize_path_schematic.md) and [on the PCB](visualize_path.md).

## Tips

- Name the components by their reference (`U3`, `R12`); the tools work with references.
- If the assistant runs a DRC to answer a question about the circuit, ask it to use the schematic analysis instead.
- For large schematics, ask about a part of the circuit (`radius` 1–3) instead of the whole graph.

## Troubleshooting

If a schematic cannot be read:

1. Check that the file exists and has the extension `.kicad_sch`
2. Open it in KiCad 9 or newer to make sure it is a valid schematic
3. Check that `kicad-cli` is found (see [Troubleshooting Guide](troubleshooting.md#kicad-cli-not-found))
