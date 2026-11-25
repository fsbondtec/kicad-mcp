"""Tests for kicad_mcp.config: KiCad install detection and the `config` command."""
import json

import pytest

from kicad_mcp import config


def _kicad(root, *versions, cli=True):
    """Create fake KiCad installs <root>/KiCad/<version>/bin/kicad-cli.exe."""
    for v in versions:
        bin_dir = root / "KiCad" / v / "bin"
        bin_dir.mkdir(parents=True)
        if cli:
            (bin_dir / "kicad-cli.exe").write_text("")


@pytest.fixture
def program_files(tmp_path, monkeypatch):
    monkeypatch.setenv("ProgramFiles", str(tmp_path))
    return tmp_path


def test_detect_prefers_newest_stable(program_files):
    _kicad(program_files, "9.0", "10.0", "10.99")
    assert config._detect_kicad_app_path().endswith("10.0")


def test_detect_nightly_only(program_files):
    _kicad(program_files, "10.99")
    assert config._detect_kicad_app_path().endswith("10.99")


def test_detect_ignores_folders_without_cli(program_files):
    _kicad(program_files, "9.0")
    _kicad(program_files, "11.0", cli=False)
    assert config._detect_kicad_app_path().endswith("9.0")


def test_detect_nothing_installed(program_files):
    assert config._detect_kicad_app_path() == ""


@pytest.fixture
def config_file(tmp_path, monkeypatch):
    path = tmp_path / "kicad-mcp.json"
    path.write_text(json.dumps({"KICAD_APP_PATH": "", "KICAD_USER_DIR": "old", "LOG_FILE": "x.log"}))
    monkeypatch.setattr(config, "CONFIG_FILE", str(path))
    return path


def test_cli_sets_value_and_keeps_others(config_file):
    assert config.cli(["config", r"KICAD_USER_DIR=C:\Users\me\KiCad"]) == 0

    data = json.loads(config_file.read_text())  # backslashes must still be valid JSON
    assert data["KICAD_USER_DIR"] == r"C:\Users\me\KiCad"
    assert data["LOG_FILE"] == "x.log"


def test_cli_rejects_unknown_key(config_file):
    before = config_file.read_text()

    assert config.cli(["config", "NOPE=1"]) == 1
    assert config.cli(["config", "KICAD_USER_DIR"]) == 1  # missing "="

    assert config_file.read_text() == before
