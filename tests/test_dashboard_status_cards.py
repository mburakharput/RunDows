"""Home shows essential actions and system data without redundant status cards."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
def method(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(SOURCE,node)

def test_home_shows_essential_sections_without_repeat_metrics():
    page=method('build_page')
    for label in ('Hızlı İşlemler','Sistem Bilgileri','İşlem Merkezi · Son işlemler'):
        assert label in page
    assert 'self.dashboard_metrics=' not in page
    assert "('system','İşletim sistemi'" not in page

def test_dashboard_refresh_keeps_snapshot_and_scan_information():
    refresh=method('refresh_dashboard')
    assert "values,events=self.dashboard_snapshot()" in refresh
    assert "if not hasattr(self,'dashboard_last_refresh'):return" in refresh
    assert "self.dashboard_last_refresh.setText(" in refresh
    assert "self.dashboard_recent" not in refresh
