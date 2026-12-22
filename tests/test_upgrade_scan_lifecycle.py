"""Guard Qt worker lifetime and retry behavior in the update center."""
import ast
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
TREE = ast.parse(SOURCE)

def method(name):
    node = next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.get_source_segment(SOURCE, node)

def test_upgrade_scan_uses_busy_flag_instead_of_deleted_worker():
    code = method('scan_updates')
    assert "getattr(self,'_upgrade_scan_busy',False)" in code
    assert "self._upgrade_scan_busy=True" in code
    assert "self.scan_worker.isRunning()" not in code
    assert 'worker.finished.connect(finished)' in code
    assert 'self._upgrade_scan_busy=False' in code
    assert 'self.scan_worker=None' in code
    assert 'worker.deleteLater()' in code

def test_search_and_selection_use_scan_busy_flag():
    assert "getattr(self,'_upgrade_scan_busy',False)" in method('search_updates_on_enter')
    assert "getattr(self,'_upgrade_scan_busy',False)" in method('update_upgrade_selection_buttons')

def test_failed_retry_only_enabled_after_completion():
    assert 'self.retry_failed_btn.setEnabled(False)' in method('record_upgrade_failures')
    assert 'self.retry_failed_btn.setEnabled(False)' in method('upgrade_finished')
    assert "self.retry_failed_btn.setEnabled(bool(failed & available))" in method('scan_updates')

def test_fresh_run_clears_old_failed_package_ids():
    code=method('preview_upgrade')
    assert 'self.last_failed_upgrades=[]' in code
    assert code.index('self.last_failed_upgrades=[]') < code.index('self.upgrade_worker=UpgradeWorker(ids)')
