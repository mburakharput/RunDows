"""Home summary cards show application status instead of repeating hardware details."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
def method(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(SOURCE,node)

def test_home_metrics_show_distinct_application_statuses():
    page=method('build_page')
    for label in ('Yüklü programlar','Bekleyen güncellemeler','Sürücü taraması','Son işlem'):
        assert label in page
    assert "('system','İşletim sistemi'" not in page

def test_home_status_uses_known_scan_results_and_does_not_claim_unrun_scans():
    refresh=method('refresh_dashboard')
    assert "getattr(self,'installed_inventory',[])" in refresh
    assert "getattr(self,'available_upgrades',[])" in refresh
    assert "getattr(self,'device_records',[])" in refresh
    assert "getattr(self,'upgrades_scanned_once',False)" in refresh
    assert 'Henüz taranmadı' in refresh
    assert "events[0].get('status')" in refresh
