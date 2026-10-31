from pathlib import Path

def test_catalog_installed_workflow():
    s=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
    assert 'def scan_catalog_installed(self):' in s
    assert 'worker=FullInventoryWorker()' in s
    assert 'self.catalog_scan_worker=worker' in s
    assert 'worker.finished.connect(finished)' in s
    assert 'self.installed_inventory=packages' in s
    assert 'check.setEnabled(pid not in self.installed_catalog_ids)' in s
    assert ' - self.installed_catalog_ids' in s
