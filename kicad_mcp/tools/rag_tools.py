import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Literal
from fastmcp import Context, FastMCP
from fastmcp.utilities.types import Image
from kicad_mcp.config import DATA_DIR
from kicad_mcp.utils import db_status
from kicad_mcp.utils import search_rag


PRELOAD_WAIT_SECONDS = 30


def _start_update_process() -> None:
    """Start 'kicad-mcp --update-db' as a detached process"""
    if getattr(sys, "frozen", False):
        cmd = [sys.executable, "--update-db"]
    else:
        cmd = [sys.executable, str(Path(__file__).resolve().parents[2] / "main.py"), "--update-db"]
    db_status.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    with open(db_status.LOG_FILE, "w", encoding="utf-8") as log:
        kwargs = dict(stdin=subprocess.DEVNULL, stdout=log, stderr=log, close_fds=True)
        if os.name == "nt":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
            try:
                subprocess.Popen(cmd, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB, **kwargs)
            except OSError:  
                subprocess.Popen(cmd, creationflags=flags, **kwargs)
        else:
            subprocess.Popen(cmd, start_new_session=True, **kwargs)


def register_rag_tools(mcp: FastMCP) -> None:

    @mcp.tool()
    def update_datasheet_db(action: Literal["start", "status"] = "start") -> dict:
        """
        Build or update the datasheet index used by search_datasheets.

        Collects the datasheet URLs of all KiCad projects, downloads new PDFs, converts
        them to markdown and embeds them. Only new or changed datasheets are processed;
        an aborted build continues where it stopped..
        """
        status = db_status.read_status()
        if db_status.is_running():
            return {**status, "state": "running"}
        if action == "status":
            if status.get("state") == "running":  # process ended without finishing
                return {**status, "state": "aborted",
                        "message": f"The last build was aborted, start it again to continue. Log: {db_status.LOG_FILE}"}
            return status or {"state": "idle", "message": "No index build has run yet."}
        _start_update_process()
        # the new process takes the lock within a few seconds; until then report nothing as started
        deadline = time.monotonic() + 30
        while not db_status.is_running():
            if time.monotonic() > deadline:
                return {"state": "error",
                        "message": f"The index build process did not start. Log: {db_status.LOG_FILE}"}
            time.sleep(0.5)
        return {"state": "started",
                "message": f"Index build started in the background. Log: {db_status.LOG_FILE}. "
                           "Call update_datasheet_db(action='status') for the progress."}

    @mcp.tool()
    async def search_datasheets(query: str, k: int = 4, ctx: Context | None = None) -> dict:
        """
        Search the indexed component datasheets for technical information.

        Use this tool whenever the user asks about:
        - Component specifications (voltage, current, frequency, temperature range)
        - Pin descriptions, pinouts or pin functions
        - Communication interfaces (I2C, SPI, UART, CAN, ...)
        - Register maps or configuration options
        - Electrical characteristics or absolute maximum ratings
        - Application circuits or recommended usage
        - Package dimensions or footprint details
        - anything slightly connected to a technical component

        Always list the pdf paths, where the information is from

        Args:
            query: Natural language description of what you are looking for.
                   Examples: "I2C address configuration", "output voltage range", "PWM frequency"
            k:     Number of results to return (default 4).

        Returns:
            A list of relevant datasheet excerpts with relevance scores.
            If a result contains a [Referenzbild: path] marker, call read_local_image
            with that path to visually inspect the diagram.
            Return die path to the pdf file where the information is from
            Returns an empty list if the RAG index is not yet ready.
        """
        # the model and index are loaded in a background thread after the server start
        waited = 0
        while not search_rag.is_ready():
            if waited >= PRELOAD_WAIT_SECONDS:
                return {
                    "success": False,
                    "message": "The datasheet search is still loading (the first start after "
                               "installing can take a minute). Try again in a few seconds.",
                    "results": [],
                }
            if ctx is not None:
                await ctx.report_progress(waited, PRELOAD_WAIT_SECONDS, "Loading the datasheet search")
            await asyncio.sleep(1)
            waited += 1

        # in a worker thread, so the embedding does not block the other tools
        results = await asyncio.to_thread(search_rag.search, query, k)

        if not results:
            return {
                "success": False,
                "message": "No results found. The index may still be initializing or no datasheets have been downloaded yet.",
                "results": [],
            }

        datasheets_referenced = sorted({r["source"] for r in results if r["source"]})

        return {
            "success": True,
            "datasheets_referenced": datasheets_referenced,
            "results": [
                {
                    "text": r["text"],
                    "score": round(r["score"], 3),
                    "source": r["source"],
                    "path": r["path"],
                    "section": r["section"],
                    "images": r["images"],
                }
                for r in results
            ],
        }

    @mcp.tool()
    async def read_local_image(image_path: str) -> Image:
        """
        Load a local image file and return it for visual analysis.

        Call this tool when a datasheet search result contains a
        [Referenzbild: /path/to/image.png] marker and you need to
        visually inspect the diagram, graph, pinout or table shown there.

        Args:
            image_path: Path to the image file exactly as shown in the
                        [Referenzbild: ...] marker.
        """
        path = Path(image_path)
        if not path.exists():
            path = Path(DATA_DIR) / "markdown" / "img" / path.name
        if not path.exists():
            raise FileNotFoundError(f"Image not found: {image_path}")

        fmt = path.suffix.lstrip(".").lower()
        if fmt not in {"png", "jpg", "jpeg", "gif", "webp"}:
            fmt = "png"

        return Image(data=path.read_bytes(), format=fmt)
