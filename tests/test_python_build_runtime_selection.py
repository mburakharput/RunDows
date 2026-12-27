"""Windows build selects available default Python 3 instead of probing fixed minor versions."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
script=(ROOT/'build-windows.ps1').read_text(encoding='utf-8')

def test_builder_uses_default_python_three():
    assert "$python = '-3'" in script
    assert "& py $python -m venv (Join-Path $projectRoot '.venv-build')" in script
    assert "foreach ($v in @('3.12','3.13','3.14'))" not in script
    assert 'Desteklenmeyen Python surumu' not in script

def test_existing_build_venv_checked_before_reuse():
    assert '$venvVersion = & $venvPython' in script
    assert 'Mevcut .venv-build farklı bir Python sürümü' in script
