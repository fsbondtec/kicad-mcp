"""
SVG files written by the highlight tools, for the SVG viewer app.

The viewer fetches them by path through the app-only tool get_svg. There is no local HTTP
server: Claude's app sandbox does not let the viewer load images from localhost. The lookup
is stateless because the client may send the viewer's request to another server instance.
"""

import glob
import os

IMAGE_VIEW_URI = "ui://kicad-svg-viewer/view.html"


def read_svg(path: str) -> str:
    """SVG text of a file in a KiCad project folder (or its CAM folder), else ValueError."""
    path = os.path.realpath(path)
    folder = os.path.dirname(path)
    if os.path.basename(folder).upper() == "CAM":
        folder = os.path.dirname(folder)
    if not path.lower().endswith(".svg") or not glob.glob(os.path.join(glob.escape(folder), "*.kicad_pro")):
        raise ValueError(f"Not an SVG of a KiCad project: {path}")
    with open(path, encoding="utf-8") as f:
        return f.read()
