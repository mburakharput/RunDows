"""Regression checks for installed-inventory refresh and repeat scans."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)

def method(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(SOURCE,node)

def test_inventory_refresh_button_available_only_in_installed_view():
    assert "button('Listeyi yenile',self.scan_catalog_installed)" in SOURCE
    assert "self.refresh_installed_button.setVisible(mode=='Bilgisayarımda Yüklü Programlar')" in method('change_installer_view')

def test_scan_guard_avoids_deleted_qthread_reaccess():
    code=method('scan_catalog_installed')
    assert "getattr(self,'catalog_scan_busy',False)" in code
    assert 'self.catalog_scan_worker.isRunning()' not in code
    assert 'self.catalog_scan_busy=True' in code

def test_thread_finished_callback_clears_worker_after_real_completion():
    code=method('scan_catalog_installed')
    assert 'worker.finished.connect(finished)' in code
    assert 'self.catalog_scan_busy=False' in code
    assert 'self.catalog_scan_worker=None' in code
    assert 'worker.deleteLater()' in code

def test_uninstall_notice_points_to_refresh_action():
    assert 'Listeyi yenile düğmesine basın.' in method('uninstall_selected_installed')

def test_refresh_is_disabled_during_scan_and_restored_after_finished():
    code=method('scan_catalog_installed')
    assert 'self.refresh_installed_button.setEnabled(False)' in code
    assert 'self.refresh_installed_button.setEnabled(True)' in code
    assert code.index('self.refresh_installed_button.setEnabled(True)') > code.index('def finished():')
