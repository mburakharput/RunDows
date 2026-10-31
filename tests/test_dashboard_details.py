"""Expanded read-only home dashboard details."""
import ast
from pathlib import Path

SRC=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SRC)
def body(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(SRC,node)

def test_details_panel_is_read_only():
    code=body('build_page')
    assert 'self.dashboard_details=QTextEdit()' in code
    assert 'self.dashboard_details.setReadOnly(True)' in code

def test_details_refresh_from_system_report():
    code=body('refresh_dashboard')
    assert 'report=system_report()' in code
    assert "self.dashboard_details.setPlainText(" in code
    for title in ('İşletim sistemi','Windows sürüm bilgisi','İşlemci','Mimari','Bellek','Disk kullanımı','Winget'):
        assert title in code

def test_memory_readout_uses_windows_api_without_mutation():
    code=body('dashboard_memory_text')
    assert 'GlobalMemoryStatusEx' in code
    assert 'ullTotalPhys' in code
    assert 'ullAvailPhys' in code
