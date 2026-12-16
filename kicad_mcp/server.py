"""
MCP server creation and configuration.
"""

import atexit
import os
import signal
import sys
import logging
import functools
from typing import Callable
from fastmcp import FastMCP

# Import resource handlers
from kicad_mcp.resources.projects import register_project_resources
from kicad_mcp.resources.files import register_file_resources
from kicad_mcp.resources.drc_resources import register_drc_resources
from kicad_mcp.resources.svg_viewer_resources import register_svg_viewer_resources


# Import tool handlers
from kicad_mcp.tools.project_tools import register_project_tools
from kicad_mcp.tools.drc_tools import register_drc_tools
from kicad_mcp.tools.graph_tools import register_graph_tools
from kicad_mcp.tools.spice_tools import register_spice_tools
from kicad_mcp.tools.rag_tools import register_rag_tools

# Import prompt handlers

# Import context management
from kicad_mcp.context import kicad_lifespan

# Track cleanup handlers
cleanup_handlers = []

# Flag to track whether we're already in shutdown process
_shutting_down = False

# Store server instance for clean shutdown
_server_instance = None


def add_cleanup_handler(handler: Callable) -> None:
    """Register a function to be called during cleanup.

    Args:
        handler: Function to call during cleanup
    """
    cleanup_handlers.append(handler)


def run_cleanup_handlers() -> None:
    """Run all registered cleanup handlers."""
    logging.info(f"Running cleanup handlers...")

    global _shutting_down

    # Prevent running cleanup handlers multiple times
    if _shutting_down:
        return

    _shutting_down = True
    logging.info(f"Running cleanup handlers...")

    for handler in cleanup_handlers:
        try:
            handler()
            logging.info(f"Cleanup handler {handler.__name__} completed successfully")
        except Exception as e:
            logging.error(f"Error in cleanup handler {handler.__name__}: {str(e)}", exc_info=True)


def shutdown_server():
    """Properly shutdown the server if it exists."""
    global _server_instance

    if _server_instance:
        try:
            logging.info(f"Shutting down KiCad MCP server")
            _server_instance = None
            logging.info(f"KiCad MCP server shutdown complete")
        except Exception as e:
            logging.error(f"Error shutting down server: {str(e)}", exc_info=True)


def register_signal_handlers(server: FastMCP) -> None:
    """Register handlers for system signals to ensure clean shutdown.

    Args:
        server: The FastMCP server instance
    """

    def handle_exit_signal(signum, frame):
        logging.info(f"Received signal {signum}, initiating shutdown...")

        # Run cleanup first
        run_cleanup_handlers()

        # Then shutdown server
        shutdown_server()

        # Exit without waiting for stdio processes which might be blocking
        os._exit(0)

    # Register for common termination signals
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            signal.signal(sig, handle_exit_signal)
            logging.info(f"Registered handler for signal {sig}")
        except (ValueError, AttributeError) as e:
            # Some signals may not be available on all platforms
            logging.error(f"Could not register handler for signal {sig}: {str(e)}")


def create_server() -> FastMCP:
    """Create and configure the KiCad MCP server."""
    logging.info(f"Initializing KiCad MCP server")

    # Try to set up KiCad Python path - Removed
    # kicad_modules_available = setup_kicad_python_path()
    kicad_modules_available = False  # Set to False as we removed the setup logic

    # if kicad_modules_available:
    #     print("KiCad Python modules successfully configured")
    # else:
    # Always print this now, as we rely on CLI
    logging.info(
        f"KiCad Python module setup removed; relying on kicad-cli for external operations."
    )

    # Build a lifespan callable with the kwarg baked in (FastMCP 2.x dropped lifespan_kwargs)
    lifespan_factory = functools.partial(
        kicad_lifespan, kicad_modules_available=kicad_modules_available
    )

    # Initialize FastMCP server
    mcp = FastMCP("KiCad", lifespan=lifespan_factory)
    logging.info(f"Created FastMCP server instance with lifespan management")

    # Register resources
    logging.info(f"Registering resources...")
    register_project_resources(mcp)
    register_file_resources(mcp)
    register_drc_resources(mcp)
    register_svg_viewer_resources(mcp)

    # Register tools
    logging.info(f"Registering tools...")
    register_project_tools(mcp)
    register_drc_tools(mcp)
    register_graph_tools(mcp)
    register_rag_tools(mcp)
    register_spice_tools(mcp)

    # Register prompts

    # Register signal handlers and cleanup
    register_signal_handlers(mcp)
    atexit.register(run_cleanup_handlers)

    # Add specific cleanup handlers
    add_cleanup_handler(lambda: logging.info(f"KiCad MCP server shutdown complete"))

    logging.info(f"Server initialization complete")
    return mcp


def setup_signal_handlers() -> None:
    """Setup signal handlers for graceful shutdown."""
    # Signal handlers are set up in register_signal_handlers
    pass


def cleanup_handler() -> None:
    """Handle cleanup during shutdown."""
    run_cleanup_handlers()


def setup_logging() -> None:
    """Configure logging for the server."""
    from kicad_mcp.config import LOG_FILE

    handlers = [logging.StreamHandler()]
    if LOG_FILE:
        handlers.append(logging.FileHandler(LOG_FILE, mode="w", encoding="utf-8"))
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=handlers,
    )


def move_stdin_off_fd0() -> None:
    """Read the MCP messages from a duplicate of stdin and point file descriptor 0 to NUL.

    The MCP stdin reader blocks in the C runtime's read() on fd 0 and holds that fd's lock
    until the client sends the next message. The Fortran runtime in scipy (imported by
    sentence-transformers in the preload thread) touches fd 0 when its DLL is loaded and
    then waits for that lock: the import hangs until the next message arrives. A duplicate
    fd has its own lock, so the reader no longer blocks fd 0.
    """
    if os.name != "nt":
        return
    try:
        sys.stdin = open(os.dup(0), "r", encoding="utf-8")
        devnull = os.open(os.devnull, os.O_RDONLY)
        os.dup2(devnull, 0)
        os.close(devnull)
    except OSError as e:
        logging.warning(f"Could not move stdin off fd 0: {e}")


def main() -> None:
    """Start the KiCad MCP server (blocking); with --update-db rebuild the datasheet index and exit."""
    if "--update-db" in sys.argv:
        from kicad_mcp.utils.update_db import run_update

        sys.exit(run_update())

    setup_logging()
    logging.info("Starting KiCad MCP server...")
    from kicad_mcp.config import CONFIG_FILE, KICAD_APP_PATH
    from kicad_mcp.utils.cli_drc import find_kicad_cli

    kicad_cli = find_kicad_cli()
    if kicad_cli:
        logging.info(f"KiCad: {KICAD_APP_PATH or '(not set)'}, kicad-cli: {kicad_cli}")
    else:
        logging.warning(
            f"kicad-cli not found (KICAD_APP_PATH: {KICAD_APP_PATH or 'not set, none detected'}). "
            f"Set KICAD_APP_PATH in {CONFIG_FILE}"
        )

    server = create_server()

    # load the datasheet search (PyTorch, model, index) while the server already answers;
    # first free fd 0, otherwise the import in the background thread hangs (see above)
    move_stdin_off_fd0()
    from kicad_mcp.utils.search_rag import start_preload

    if start_preload():
        logging.info("Loading the datasheet search in the background")

    try:
        server.run()  # FastMCP manages its own event loop
    except KeyboardInterrupt:
        logging.info("Server interrupted by user")
    except Exception as e:
        logging.error(f"Server error: {e}")
    finally:
        logging.info("Server shutdown complete")


if __name__ == "__main__":
    main()
