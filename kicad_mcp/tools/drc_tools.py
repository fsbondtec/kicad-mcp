"""
Design Rule Check (DRC) tools for KiCad PCB files.
"""

import os
from typing import Dict, Any
from fastmcp import FastMCP

from kicad_mcp.utils.file_utils import get_project_files
from kicad_mcp.utils.drc_history import save_drc_result, get_drc_history, compare_with_previous

# Import implementations
from kicad_mcp.utils.cli_drc import run_drc_via_cli


def register_drc_tools(mcp: FastMCP) -> None:
    """Register DRC tools with the MCP server.

    Args:
        mcp: The FastMCP server instance
    """

    @mcp.tool()
    def get_drc_history_tool(project_path: str) -> Dict[str, Any]:
        """Get the DRC check history for a KiCad project.

        Args:
            project_path: Path to the KiCad project file (.kicad_pro)

        Returns:
            Dictionary with DRC history entries
        """
        # print(f"Getting DRC history for project: {project_path}", file=sys.stderr)

        if not os.path.exists(project_path):
            # print(f"Project not found: {project_path}", file=sys.stderr)
            return {"success": False, "error": f"Project not found: {project_path}"}

        # Get history entries
        history_entries = get_drc_history(project_path)

        # Calculate trend information
        trend = None
        if len(history_entries) >= 2:
            first = history_entries[-1]  # Oldest entry
            last = history_entries[0]  # Newest entry

            first_violations = first.get("total_violations", 0)
            last_violations = last.get("total_violations", 0)

            if first_violations > last_violations:
                trend = "improving"
            elif first_violations < last_violations:
                trend = "degrading"
            else:
                trend = "stable"

        return {
            "success": True,
            "project_path": project_path,
            "history_entries": history_entries,
            "entry_count": len(history_entries),
            "trend": trend,
        }

    @mcp.tool()
    async def run_drc_check(project_path: str) -> Dict[str, Any]:
        """Run a Design Rule Check on a KiCad PCB file.

        Unconnected items (unrouted connections) are counted in total_violations and listed
        separately in unconnected_items / unconnected_count.

        Args:
            project_path: Path to the KiCad project file (.kicad_pro)

        Returns:
            Dictionary with DRC results and statistics
        """
        # print(f"Running DRC check for project: {project_path}")

        if not os.path.exists(project_path):
            # print(f"Project not found: {project_path}")
            return {"success": False, "error": f"Project not found: {project_path}"}

        # Get PCB file from project
        files = get_project_files(project_path)
        if "pcb" not in files:
            # print("PCB file not found in project")
            return {"success": False, "error": "PCB file not found in project"}

        pcb_file = files["pcb"]
        
        # Run DRC using the appropriate approach
        drc_results = None
        
        drc_results = await run_drc_via_cli(pcb_file)

        # Process and save results if successful
        if drc_results and drc_results.get("success", False):
            # Compare with the previous run before this one becomes the newest entry
            comparison = compare_with_previous(project_path, drc_results)

            # Save results to history
            save_drc_result(project_path, drc_results)

            if comparison:
                drc_results["comparison"] = comparison

    
        elif drc_results:
            # Pass or print a warning if needed
            pass
        else:
            # Pass or print an error if needed
            pass


        return drc_results or {"success": False, "error": "DRC check failed with an unknown error"}
