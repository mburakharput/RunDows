"""Python build version probes must survive Windows PowerShell quote handling."""
from pathlib import Path

SCRIPT=(Path(__file__).resolve().parents[2]/'build-windows.ps1').read_text(encoding='utf-8')

def test_version_probes_avoid_double_quoted_python_literals():
    command="import sys; print(str(sys.version_info.major)+chr(46)+str(sys.version_info.minor))"
    assert SCRIPT.count(command)==2
    assert 'print("%d.%d" % sys.version_info[:2])' not in SCRIPT

def test_default_python_three_still_used():
    assert "$python = '-3'" in SCRIPT
    assert "& py $python -m venv (Join-Path $projectRoot '.venv-build')" in SCRIPT
