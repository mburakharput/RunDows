"""Upgrade failures remain visible and retry requires fresh eligibility."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def test_upgrade_worker_exposes_failed_package_ids():
    code=(ROOT/'main.py').read_text(encoding='utf-8')
    worker=code.split('class UpgradeWorker(QThread):',1)[1].split('class FullInventoryWorker(QThread):',1)[0]
    assert 'failures=Signal(list)' in worker
    assert 'failed_ids.append(pid)' in worker
    assert 'self.failures.emit(failed_ids)' in worker


def test_retry_requires_current_scan_and_confirmation():
    code=(ROOT/'main.py').read_text(encoding='utf-8')
    retry=code.split('    def retry_failed_upgrades(self):',1)[1].split('    def toggle_upgrade_details(self):',1)[0]
    assert "getattr(self,'available_upgrades',[])" in retry
    assert 'self.preview_upgrade()' in retry
    assert "self.selected_upgrades=set(valid)" in retry
    preview=code.split('    def preview_upgrade(self):',1)[1].split('    def toggle_upgrade_details(self):',1)[0]
    assert 'QMessageBox.question' in preview


def test_failure_details_saved_in_history():
    code=(ROOT/'main.py').read_text(encoding='utf-8')
    finished=code.split('    def upgrade_finished(self,ok,failed,aborted):',1)[1].split('    def placeholder_table(self,cols):',1)[0]
    assert "'failed_packages'" in finished
