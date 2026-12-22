"""Failed Winget update scans preserve the last successful inventory."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
def method(name):
    return next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)

def test_update_scan_error_returns_before_replacing_results():
    node=method('show_scan_results')
    source=ast.get_source_segment(SOURCE,node)
    assert "if error:" in source
    assert 'Önceki başarılı tarama sonuçları korunuyor.' in source
    assert source.index('if error:') < source.index('self.available_upgrades=items')
    branch=next(n for n in ast.walk(node) if isinstance(n,ast.If) and isinstance(n.test,ast.Name) and n.test.id=='error')
    assert any(isinstance(item,ast.Return) for item in branch.body)

def test_valid_empty_scan_still_updates_results():
    source=ast.get_source_segment(SOURCE,method('show_scan_results'))
    assert 'self.upgrades_scanned_once=True' in source
    assert 'self.available_upgrades=items' in source
