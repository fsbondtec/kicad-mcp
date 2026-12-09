"""Lock and status file of the datasheet index build."""
import pytest

from kicad_mcp.utils import db_status


@pytest.fixture(autouse=True)
def cache_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(db_status, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(db_status, "LOCK_FILE", tmp_path / "update.lock")
    monkeypatch.setattr(db_status, "STATUS_FILE", tmp_path / "update_status.json")


def test_second_lock_fails_while_held():
    lock = db_status.acquire_lock()
    assert lock is not None
    assert db_status.acquire_lock() is None
    assert db_status.is_running()
    lock.release()
    assert not db_status.is_running()


def test_is_running_does_not_keep_the_lock():
    assert not db_status.is_running()
    lock = db_status.acquire_lock()
    assert lock is not None
    lock.release()


def test_status_is_merged():
    assert db_status.read_status() == {}
    db_status.mark_started()
    db_status.write_status(phase="embedding", done=3, total=10)
    status = db_status.read_status()
    assert status["state"] == "running"
    assert (status["phase"], status["done"], status["total"]) == ("embedding", 3, 10)
    assert status["started"] and status["updated"]
