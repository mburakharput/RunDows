"""Installer build must verify output artifacts before reporting success."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=(ROOT/'Windows_Kurulum_Olustur.ps1').read_text(encoding='utf-8')

def test_pyinstaller_output_and_assets_are_required():
    assert "'dist\\RunDows\\RunDows.exe'" in SCRIPT
    assert "'dist\\RunDows\\_internal\\assets'" in SCRIPT
    assert "Test-Path -LiteralPath $builtExe -PathType Leaf" in SCRIPT
    assert "Test-Path -LiteralPath $builtAssets -PathType Container" in SCRIPT

def test_final_setup_file_is_checked():
    assert 'output\\RunDows-$version-Setup-x64.exe' in SCRIPT
    assert 'Test-Path -LiteralPath $setupFile -PathType Leaf' in SCRIPT
