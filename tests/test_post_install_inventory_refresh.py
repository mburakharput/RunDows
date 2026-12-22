"""Install results remain readable and refresh the installed inventory safely."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
def method(name):
    return ast.get_source_segment(SOURCE,next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_per_package_results_have_clear_success_failure_marks():
    code=method('show_install_package_result')
    assert "symbol='✓' if succeeded else '✕'" in code
    assert 'self.install_progress.setValue(number)' in code
    assert 'self.install_log.append(' in code

def test_successful_install_rechecks_inventory():
    code=method('install_finished')
    assert "if success and not aborted and hasattr(self,'refresh_installed_button')" in code
    assert 'self.scan_catalog_installed()' in code

def test_inventory_scan_keeps_background_busy_guard():
    code=method('scan_catalog_installed')
    assert "getattr(self,'catalog_scan_busy',False)" in code
    assert 'worker=FullInventoryWorker()' in code
