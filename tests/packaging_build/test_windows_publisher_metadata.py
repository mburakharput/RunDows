"""Verify that Windows EXE and installer publisher metadata is configured."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BUILD=(ROOT/'build-windows.ps1').read_text(encoding='utf-8')
META=(ROOT/'scripts/build/version_info.py').read_text(encoding='utf-8')
ISS=(ROOT/'installer'/'rundows.iss').read_text(encoding='utf-8')

def test_exe_version_metadata_uses_release_config_and_publisher():
    assert 'release-config.json' in META
    assert '"CompanyName": "mburakharput"' in META
    assert '"FileVersion": version' in META
    assert '"ProductVersion": version' in META
    assert 'StringFileInfo(' in META
    assert 'VarFileInfo(' in META

def test_pyinstaller_embeds_version_information():
    assert "& $venvPython (Join-Path $projectRoot 'scripts/build/version_info.py')" in BUILD
    assert '--version-file $versionResource' in BUILD
    assert 'Test-Path -LiteralPath $versionResource -PathType Leaf' in BUILD

def test_setup_publisher_fields():
    assert 'AppPublisher=mburakharput' in ISS
    assert 'VersionInfoCompany=mburakharput' in ISS
    assert 'VersionInfoProductName=RunDows' in ISS
