"""PackPilot build must validate the final application before writing metadata."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCRIPT=(ROOT/'build-windows.ps1').read_text(encoding='utf-8-sig')

def test_pyinstaller_output_and_assets_are_required():
    assert "$finalExe = Join-Path $dist 'RunDows.exe'" in SCRIPT
    assert "$internal = Join-Path $dist '_internal'" in SCRIPT
    assert 'Test-Path -LiteralPath $finalExe -PathType Leaf' in SCRIPT
    assert "Test-Path -LiteralPath (Join-Path $internal 'assets') -PathType Container" in SCRIPT

def test_packpilot_build_metadata_is_written_after_artifact_validation():
    assert "'windows-build.json'" in SCRIPT
    assert SCRIPT.index('Test-Path -LiteralPath $finalExe -PathType Leaf') < SCRIPT.index('WriteAllText($buildMetadata')
