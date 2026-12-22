"""Dashboard status follows completed scans, including valid zero-result scans."""
import ast
from pathlib import Path

SRC=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SRC)

def method(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(SRC,node)

def test_home_refresh_no_longer_depends_on_removed_status_cards():
    body=method('refresh_dashboard')
    assert "if not hasattr(self,'dashboard_last_refresh'):return" in body
    assert 'values,events=self.dashboard_snapshot()' in body
    assert 'self.dashboard_metrics' not in body
    assert 'self.dashboard_detail_cards' in body

def test_completed_inventory_scan_updates_home():
    body=method('catalog_installed_finished')
    assert 'self._inventory_scanned_once=True' in body
    assert 'self.refresh_dashboard()' in body

def test_completed_driver_scan_updates_home():
    body=method('scan_devices')
    assert 'self._devices_scanned_once=True' in body
    assert 'self.refresh_dashboard()' in body

def test_updates_scan_refreshes_home():
    assert 'self.refresh_dashboard()' in method('show_scan_results')
