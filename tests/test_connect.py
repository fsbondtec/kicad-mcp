"""Tests for kicad_mcp.connect (client config registration); all paths point into tmp_path."""
import json
import os

import pytest

from kicad_mcp import connect


@pytest.fixture
def env(tmp_path, monkeypatch):
    """Fake home/APPDATA/LOCALAPPDATA so no real client config is touched."""
    home = tmp_path / "home"
    appdata = home / "AppData" / "Roaming"
    localappdata = home / "AppData" / "Local"
    for d in (home, appdata, localappdata):
        d.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("APPDATA", str(appdata))
    monkeypatch.setenv("LOCALAPPDATA", str(localappdata))
    return home, appdata


def _desktop_config(appdata):
    return appdata / "Claude" / "claude_desktop_config.json"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_connect_keeps_other_settings(env):
    home, appdata = env
    cfg = _desktop_config(appdata)
    cfg.parent.mkdir(parents=True)
    cfg.write_text(json.dumps({
        "mcpServers": {"other": {"command": "other.exe"}},
        "preferences": {"theme": "dark"},
    }), encoding="utf-8")

    assert connect.cli(["connect", "--client", "claude-desktop"]) == 0

    data = _read(cfg)
    assert data["preferences"] == {"theme": "dark"}
    assert data["mcpServers"]["other"] == {"command": "other.exe"}
    assert data["mcpServers"]["kicad"] == connect._command()
    assert (cfg.parent / (cfg.name + ".bak")).exists()


def test_connect_replaces_old_entry(env):
    home, appdata = env
    cfg = _desktop_config(appdata)
    cfg.parent.mkdir(parents=True)
    cfg.write_text(json.dumps({"mcpServers": {"kicad": {"command": "old.exe"}}}), encoding="utf-8")

    connect.cli(["connect", "--client", "claude-desktop"])

    servers = _read(cfg)["mcpServers"]
    assert list(servers) == ["kicad"]
    assert servers["kicad"]["command"] != "old.exe"


def test_connect_creates_missing_file(env):
    home, appdata = env

    assert connect.cli(["connect", "--client", "cursor"]) == 0

    assert _read(home / ".cursor" / "mcp.json")["mcpServers"]["kicad"] == connect._command()


def test_invalid_json_untouched(env, capsys):
    home, appdata = env
    cfg = _desktop_config(appdata)
    cfg.parent.mkdir(parents=True)
    cfg.write_text("{ not json", encoding="utf-8")

    assert connect.cli(["connect", "--client", "claude-desktop"]) == 1

    assert cfg.read_text(encoding="utf-8") == "{ not json"
    assert "error" in capsys.readouterr().out


def test_vscode_format(env):
    home, appdata = env

    connect.cli(["connect", "--client", "vscode"])

    data = _read(appdata / "Code" / "User" / "mcp.json")
    assert "mcpServers" not in data
    assert data["servers"]["kicad"]["type"] == "stdio"
    assert data["servers"]["kicad"]["command"] == connect._command()["command"]


def test_only_detected_clients(env):
    home, appdata = env
    (appdata / "Claude").mkdir()  # only Claude Desktop is "installed"

    assert connect.cli(["connect"]) == 0

    assert _desktop_config(appdata).exists()
    assert not (home / ".cursor").exists()
    assert not (home / ".claude.json").exists()
    assert not (appdata / "Code").exists()


def test_disconnect_removes_only_kicad(env, capsys):
    home, appdata = env
    cfg = _desktop_config(appdata)
    cfg.parent.mkdir(parents=True)
    cfg.write_text(json.dumps({"mcpServers": {"other": {"command": "other.exe"}}}), encoding="utf-8")
    connect.cli(["connect", "--client", "claude-desktop"])

    assert connect.cli(["disconnect", "--client", "claude-desktop"]) == 0
    assert _read(cfg)["mcpServers"] == {"other": {"command": "other.exe"}}

    capsys.readouterr()
    connect.cli(["disconnect", "--client", "claude-desktop"])
    assert "not registered" in capsys.readouterr().out


def test_no_temp_files_left(env):
    home, appdata = env

    connect.cli(["connect", "--client", "cursor"])

    assert [f for f in os.listdir(home / ".cursor") if f.endswith(".tmp")] == []
