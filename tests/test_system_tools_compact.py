"""Sistem Araçları: redundant inactive tiles are removed, working actions stay."""
import ast
from pathlib import Path

source=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
tree=ast.parse(source)
node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='tools')
body=ast.get_source_segment(source,node)

def test_system_tools_has_no_redundant_large_tiles():
    assert 'self.grid(l,[' not in body
    assert 'self.tile(' not in body

def test_system_tools_preserves_windows_links_and_reports():
    for name in ('Başlangıç','Depolama','Windows Update','Windows hakkında'):
        assert name in body
    assert 'self.open_windows_uri(u)' in body
    assert 'self.preview_report' in body
    assert 'self.report' in body
