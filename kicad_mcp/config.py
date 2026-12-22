"""
Configuration settings for the KiCad MCP server.

This module provides platform-specific configuration for KiCad integration,
including file paths, extensions, component libraries, and operational constants.
All settings are determined at import time based on the operating system.

Module Variables:
    system (str): Operating system name from platform.system()
    KICAD_USER_DIR (str): User's KiCad documents directory
    KICAD_APP_PATH (str): KiCad application installation path
    ADDITIONAL_SEARCH_PATHS (List[str]): Additional project search locations
    DEFAULT_PROJECT_LOCATIONS (List[str]): Common project directory patterns
    KICAD_PYTHON_BASE (str): KiCad Python framework base path (macOS only)
    KICAD_EXTENSIONS (Dict[str, str]): KiCad file extension mappings
    DATA_EXTENSIONS (List[str]): Recognized data file extensions
    CIRCUIT_DEFAULTS (Dict[str, Union[float, List[float]]]): Default circuit parameters
    COMMON_LIBRARIES (Dict[str, Dict[str, Dict[str, str]]]): Component library mappings
    DEFAULT_FOOTPRINTS (Dict[str, List[str]]): Default footprint suggestions per component
    PROGRESS_CONSTANTS (Dict[str, int]): Progress reporting percentage values
    DISPLAY_CONSTANTS (Dict[str, int]): UI display configuration values

Platform Support:
    - macOS (Darwin): Full support with application bundle paths
    - Windows: Standard installation paths
    - Linux: System package paths
    - Unknown: Defaults to macOS paths for compatibility

Dependencies:
    - os: File system operations and environment variables
    - platform: Operating system detection
"""

import glob
import json
import os
import platform
import sys

# Determine operating system for platform-specific configuration
# Returns 'Darwin' (macOS), 'Windows', 'Linux', or other
system = platform.system()


def _detect_kicad_app_path() -> str:
    """Newest KiCad under Program Files that has kicad-cli, only full version"""
    root = os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "KiCad")
    found = []
    for d in glob.glob(os.path.join(root, "*")):
        try:
            version = tuple(int(p) for p in os.path.basename(d).split("."))
        except ValueError:
            continue
        if os.path.isfile(os.path.join(d, "bin", "kicad-cli.exe")):
            found.append((version[-1] == 99, version, d))  # stable sorts before nightly
    return min(found, key=lambda f: (f[0], [-v for v in f[1]]))[2] if found else ""

# default paths
if system == "Darwin":  # macOS
    _DEFAULT_USER_DIR = os.path.expanduser("~/Documents/KiCad")
    _DEFAULT_APP_PATH = "/Applications/KiCad/KiCad.app"
elif system == "Windows":
    _DEFAULT_USER_DIR = next(
        (d for d in (os.path.expanduser("~/Documents/KiCad"), os.path.expanduser("~/KiCad"))
         if os.path.isdir(d)),
        os.path.expanduser("~/Documents/KiCad"),
    )
    _DEFAULT_APP_PATH = ""  
elif system == "Linux":
    _DEFAULT_USER_DIR = os.path.expanduser("~/KiCad")
    _DEFAULT_APP_PATH = "/usr/share/kicad"
else:
    _DEFAULT_USER_DIR = os.path.expanduser("~/Documents/KiCad")
    _DEFAULT_APP_PATH = "/Applications/KiCad/KiCad.app"

if getattr(sys, "frozen", False):
    _APP_DIR = os.path.dirname(sys.executable)
else:
    _APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _default_config_file(app_dir: str) -> str:
    """kicad-mcp.json next to the program
    """
    extension_dir, name = os.path.split(app_dir)
    if name == "server" and os.path.isfile(os.path.join(extension_dir, "manifest.json")):
        return os.path.join(os.path.expanduser("~"), ".kicad-mcp", "kicad-mcp.json")
    return os.path.join(app_dir, "kicad-mcp.json")


# KICAD_MCP_CONFIG overrides the default location
CONFIG_FILE = os.path.expandvars(os.environ.get("KICAD_MCP_CONFIG") or _default_config_file(_APP_DIR))
# Base directory: relative paths in the config (data/, rag_cache/) are taken relative to it.
BASE_DIR = os.path.dirname(os.path.abspath(CONFIG_FILE))
_DEFAULT_CONFIG = {
    "KICAD_APP_PATH": _DEFAULT_APP_PATH, 
    "KICAD_USER_DIR": _DEFAULT_USER_DIR,
    "SEARCH_PATHS": [],
    "DATA_DIR": "data",
    "RAG_CACHE_DIR": "rag_cache",
    "LOG_FILE": "",
}
_config = dict(_DEFAULT_CONFIG)
try:
    if os.path.isfile(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as _f:
            _config.update(json.load(_f))
    else:
        os.makedirs(BASE_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as _f:
            json.dump(_DEFAULT_CONFIG, _f, indent=2)
except Exception as e:
    print(f"[Warning] Could not load or create {CONFIG_FILE}: {e}", file=sys.stderr)


def _store_extension_project_dir(config_file: str, value: str) -> str:
    """Save the project folder chosen in the Claude Desktop extension settings in the config file.

    """
    value = value.strip()
    if "${" in value:  
        value = ""
    try:
        with open(config_file, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("EXTENSION_PROJECT_DIR", "") != value:
            data["EXTENSION_PROJECT_DIR"] = value
            tmp = f"{config_file}.{os.getpid()}.tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp, config_file)
    except Exception as e:  
        print(f"[Warning] Could not save the project folder in {config_file}: {e}", file=sys.stderr)
    return value


if "KICAD_EXTENSION_PROJECT_DIR" in os.environ:
    _config["EXTENSION_PROJECT_DIR"] = _store_extension_project_dir(
        CONFIG_FILE, os.environ["KICAD_EXTENSION_PROJECT_DIR"]
    )


def cli(argv: list[str]) -> int:
    """set values in kicad-mcp.json"""
    with open(CONFIG_FILE, encoding="utf-8") as f:  
        data = json.load(f)
    for arg in argv[1:]:
        key, sep, value = arg.partition("=")
        if not sep or key not in _DEFAULT_CONFIG:
            print(f"unknown setting: {arg} (known: {', '.join(_DEFAULT_CONFIG)})")
            return 1
        data[key] = value
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"updated {CONFIG_FILE}")
    return 0


def _path(value: str) -> str:
    """Expand ~ and %VARS%; relative paths are taken relative to BASE_DIR."""
    value = os.path.expandvars(os.path.expanduser(value))
    return value if os.path.isabs(value) else os.path.join(BASE_DIR, value)


KICAD_USER_DIR = os.path.expanduser(_config["KICAD_USER_DIR"])
# KiCad installation (kicad-cli, ngspice)
KICAD_APP_PATH = _config["KICAD_APP_PATH"] or (_detect_kicad_app_path() if system == "Windows" else "")
DATA_DIR = _path(_config["DATA_DIR"])
RAG_CACHE_DIR = _path(_config["RAG_CACHE_DIR"])
LOG_FILE = _path(_config["LOG_FILE"]) if _config["LOG_FILE"] else ""

# Additional project search paths: SEARCH_PATHS and the folder chosen in the extension settings, KICAD_SEARCH_PATHS from the environment
ADDITIONAL_SEARCH_PATHS = []
for path in [*_config["SEARCH_PATHS"], _config.get("EXTENSION_PROJECT_DIR", "")] + os.environ.get("KICAD_SEARCH_PATHS", "").split(","):
    if path.strip():
        expanded_path = os.path.expandvars(os.path.expanduser(path.strip()))
        if os.path.exists(expanded_path) and expanded_path not in ADDITIONAL_SEARCH_PATHS:
            ADDITIONAL_SEARCH_PATHS.append(expanded_path)

# Auto-detect common project locations for convenient project discovery
# These are typical directory names users create for electronics projects
DEFAULT_PROJECT_LOCATIONS = [
    "~/Documents/PCB",  # Common Windows/macOS location
    "~/PCB",  # Simple home directory structure
    "~/Electronics",  # Generic electronics projects
    "~/Projects/Electronics",  # Organized project structure
    "~/Projects/PCB",  # PCB-specific project directory
    "~/Projects/KiCad",  # KiCad-specific project directory
]

# Add existing default locations to search paths
# Avoids duplicates and only includes directories that actually exist
for location in DEFAULT_PROJECT_LOCATIONS:
    expanded_path = os.path.expanduser(location)
    if os.path.exists(expanded_path) and expanded_path not in ADDITIONAL_SEARCH_PATHS:
        ADDITIONAL_SEARCH_PATHS.append(expanded_path)

# Base path to KiCad's Python framework for API access
# macOS bundles Python framework within the application
if system == "Darwin":  # macOS
    KICAD_PYTHON_BASE = os.path.join(
        KICAD_APP_PATH, "Contents/Frameworks/Python.framework/Versions"
    )
else:
    # Linux/Windows use system Python or require dynamic detection
    KICAD_PYTHON_BASE = ""  # Will be determined dynamically in python_path.py


# KiCad file extension mappings for project file identification
# Used by file discovery and validation functions
KICAD_EXTENSIONS = {
    "project": ".kicad_pro",
    "pcb": ".kicad_pcb",
    "schematic": ".kicad_sch",
    "design_rules": ".kicad_dru",
    "worksheet": ".kicad_wks",
    "footprint": ".kicad_mod",
    "netlist": "_netlist.net",
    "kibot_config": ".kibot.yaml",
}

# Additional data file extensions that may be part of KiCad projects
# Includes manufacturing files, component data, and export formats
DATA_EXTENSIONS = [
    ".csv",  # BOM or other data
    ".pos",  # Component position file
    ".net",  # Netlist files
    ".zip",  # Gerber files and other archives
    ".drl",  # Drill files
]

# Default parameters for circuit creation and component placement
# Values in mm unless otherwise specified, following KiCad conventions
CIRCUIT_DEFAULTS = {
    "grid_spacing": 1.0,  # Default grid spacing in mm for user coordinates
    "component_spacing": 10.16,  # Default component spacing in mm
    "wire_width": 6,  # Default wire width in KiCad units (0.006 inch)
    "text_size": [1.27, 1.27],  # Default text size in mm
    "pin_length": 2.54,  # Default pin length in mm
}

# Predefined component library mappings for quick circuit creation
# Maps common component types to their KiCad library and symbol names
# Organized by functional categories: basic, power, connectors
COMMON_LIBRARIES = {
    "basic": {
        "resistor": {"library": "Device", "symbol": "R"},
        "capacitor": {"library": "Device", "symbol": "C"},
        "inductor": {"library": "Device", "symbol": "L"},
        "led": {"library": "Device", "symbol": "LED"},
        "diode": {"library": "Device", "symbol": "D"},
    },
    "power": {
        "vcc": {"library": "power", "symbol": "VCC"},
        "gnd": {"library": "power", "symbol": "GND"},
        "+5v": {"library": "power", "symbol": "+5V"},
        "+3v3": {"library": "power", "symbol": "+3V3"},
        "+12v": {"library": "power", "symbol": "+12V"},
        "-12v": {"library": "power", "symbol": "-12V"},
    },
    "connectors": {
        "conn_2pin": {"library": "Connector", "symbol": "Conn_01x02_Male"},
        "conn_4pin": {"library": "Connector_Generic", "symbol": "Conn_01x04"},
        "conn_8pin": {"library": "Connector_Generic", "symbol": "Conn_01x08"},
    },
}

# Suggested footprints for common components, ordered by preference
# SMD variants listed first, followed by through-hole alternatives
DEFAULT_FOOTPRINTS = {
    "R": [
        "Resistor_SMD:R_0805_2012Metric",
        "Resistor_SMD:R_0603_1608Metric",
        "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal",
    ],
    "C": [
        "Capacitor_SMD:C_0805_2012Metric",
        "Capacitor_SMD:C_0603_1608Metric",
        "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm",
    ],
    "LED": ["LED_SMD:LED_0805_2012Metric", "LED_THT:LED_D5.0mm"],
    "D": ["Diode_SMD:D_SOD-123", "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal"],
}

# Progress percentage milestones for long-running operations
# Provides consistent progress reporting across different tools
PROGRESS_CONSTANTS = {
    "start": 10,  # Initial progress percentage
    "detection": 20,  # Progress after CLI detection
    "setup": 30,  # Progress after setup complete
    "processing": 50,  # Progress during processing
    "finishing": 70,  # Progress when finishing up
    "validation": 90,  # Progress during validation
    "complete": 100,  # Progress when complete
}

# User interface display configuration values
# Controls how much information is shown in previews and summaries
DISPLAY_CONSTANTS = {
    "bom_preview_limit": 20,  # Maximum number of BOM items to show in preview
}
