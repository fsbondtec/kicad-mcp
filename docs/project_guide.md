# KiCad Project Management Guide

This guide explains how to use the project management features in the KiCad MCP Server.

## Overview

The project management functionality allows you to:

1. List all KiCad projects in the configured folders
2. View detailed information about specific projects
3. Open a project in KiCad

## Quick Reference

| Task | Example Prompt |
|------|---------------|
| List all projects | `List all my KiCad projects` |
| View project details | `Show details for my KiCad project at C:/Users/me/Documents/KiCad/my_project/my_project.kicad_pro` |
| Open in KiCad | `Open my power supply project in KiCad` |

## Using Project Management Features

### Listing Projects

To see all KiCad projects available on your system:

```
Could you list all my KiCad projects?
```

This will:
- Search your KiCad projects folder (`KICAD_USER_DIR`, typically `~/Documents/KiCad`)
- Search any additional directories specified in your configuration
- Display a formatted list of projects with:
  - Project names
  - File paths
  - Last modified dates

#### How Project Discovery Works

Projects are discovered by:
1. Looking in `KICAD_USER_DIR`
2. Searching the folders in `SEARCH_PATHS` (`kicad-mcp.json`) and the `KICAD_SEARCH_PATHS` environment variable
3. Looking in common project directories (automatically detected)

### Viewing Project Details

To get detailed information about a specific project:

```
Show me details about my power supply project
```

This will display the associated files (schematic, PCB, netlist, ...) and the metadata of the project file.

Example output of the `kicad://project/...` resource:
```
# Project: my_project

## Project Files
- **project**: C:/Users/me/Documents/KiCad/my_project/my_project.kicad_pro
- **pcb**: C:/Users/me/Documents/KiCad/my_project/my_project.kicad_pcb
- **schematic**: C:/Users/me/Documents/KiCad/my_project/my_project.kicad_sch

## Project Settings
- **filename**: my_project.kicad_pro
- **version**: 3
```


## Project Resources and Tools

| Tool / Resource | Description |
|-----------------|-------------|
| `list_projects()` | Finds and lists all KiCad projects in the configured folders |
| `get_project_structure(project_path)` | Name, folder and files of a project |
| `open_kicad_project(project_path)` | Opens the project in the KiCad project manager of the installation in `KICAD_APP_PATH` (Windows) |
| `kicad://project/{project_path}` (resource) | Files and settings of a project |

## Tips for Project Management

### Best Practices

For smooth project management:

1. **Use consistent naming**: Keep project filenames consistent and meaningful
2. **Organize by functionality**: Group related projects in themed directories
3. **Include documentation**: Add README files or documentation in project directories
4. **Back up regularly**: Create backups of important projects
5. **Use version control**: Consider using git for tracking project changes


## Troubleshooting

### Projects Not Found

If your projects aren't being discovered:

1. Check `KICAD_USER_DIR` and `SEARCH_PATHS` in `kicad-mcp.json` (see [Configuration Guide](configuration.md))
2. Verify that projects have the `.kicad_pro` extension
3. Check if you have read permissions for the specified directories
4. Try using absolute paths instead of relative paths
5. Restart the MCP client after changing the configuration

