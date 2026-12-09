"""
KiCad MCP Server.

A Model Context Protocol (MCP) server for KiCad electronic design automation (EDA) files.
Import submodules directly (e.g. kicad_mcp.server): importing the package itself stays light.
"""

import os

# OpenBLAS (in numpy and faiss) reserves a buffer per CPU thread when it is loaded: ~2 GB #
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

__version__ = "0.1.0"
__author__ = "Lama Al Rajih"
__description__ = "Model Context Protocol server for KiCad on Mac, Windows, and Linux"
