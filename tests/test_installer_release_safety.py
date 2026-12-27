"""Build configuration safety: consistent versions and safe in-place upgrades."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BUILD=(ROOT/'build-windows.ps1').read_text(encoding='utf-8')
SETUP=(ROOT/'installer'/'rundows.iss').read_text(encoding='utf-8')

def test_build_stops_on_application_version_mismatch():
    assert "release-config.json" in BUILD
    assert "main.py" in BUILD
    assert "APP_VERSION" in BUILD
    assert "if ($match.Groups[1].Value -ne [string]$configuration.version)" in BUILD
    assert 'main.py ve release-config.json kaynak sürümleri uyuşmuyor.' in BUILD

def test_inno_setup_closes_running_app_before_replacement():
    assert "CloseApplications=yes" in SETUP
    assert "RestartApplications=no" in SETUP
    assert 'PrivilegesRequired=lowest' in SETUP
