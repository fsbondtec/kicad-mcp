"""Lock and status file of the datasheet index build"""
import json
import time
from pathlib import Path

from filelock import FileLock, Timeout

from kicad_mcp.config import RAG_CACHE_DIR

CACHE_DIR = Path(RAG_CACHE_DIR)
LOCK_FILE = CACHE_DIR / "update.lock"
STATUS_FILE = CACHE_DIR / "update_status.json"
LOG_FILE = CACHE_DIR / "update.log"


def acquire_lock(wait: float = 0.0) -> FileLock | None:
    """Return the held lock, or None if another build holds it (after trying for `wait` seconds).

    The operating system drops the lock when the process ends, so a killed build never blocks the next one.
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    lock = FileLock(LOCK_FILE)
    try:
        lock.acquire(timeout=wait)
        return lock
    except Timeout:
        return None


def is_running() -> bool:
    lock = acquire_lock()
    if lock is None:
        return True
    lock.release()
    return False


def mark_started() -> None:
    write_status(state="running", phase="starting", done=0, total=0, current="", message="",
                 started=time.strftime("%Y-%m-%d %H:%M:%S"), finished="")


def read_status() -> dict:
    try:
        return json.loads(STATUS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_status(**fields) -> None:
    """Merge fields into the status file; best effort, a failed write must not stop the build."""
    data = read_status()
    data.update(fields, updated=time.strftime("%Y-%m-%d %H:%M:%S"))
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        STATUS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except OSError:
        pass
