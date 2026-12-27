"""Installer QThread lifecycle and cancellation regressions."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)

def method(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(SOURCE,node)

def test_install_repeat_click_uses_busy_flag():
    code=method('preview_install')
    assert "getattr(self,'_install_busy',False)" in code
    assert 'self.installer_worker.isRunning()' not in code
    assert 'self._install_busy=True' in code

def test_install_worker_reference_cleared_after_thread_finishes():
    code=method('preview_install')
    assert 'worker.finished.connect(finished)' in code
    assert 'self._install_busy=False' in code
    assert 'self.installer_worker=None' in code
    assert 'worker.deleteLater()' in code

def test_install_cancel_uses_safe_flag():
    code=method('cancel_install')
    assert "getattr(self,'_install_busy',False)" in code
    assert 'self.installer_worker.isRunning()' not in code

def test_cancelled_install_reported_and_logged():
    code=method('install_finished')
    assert 'self.installer_worker.abort' in code
    assert 'operation_result(success,failure,aborted,self.language)' in code
    from rundows.operations.feedback import operation_result
    assert operation_result(0,0,True,'tr').startswith('Durduruldu')
    assert "'cancelled':aborted" in code

def test_cancel_button_disables_after_request_and_completion():
    assert 'self.install_cancel_btn.setEnabled(False)' in method('cancel_install')
    assert 'self.install_cancel_btn.setEnabled(False)' in method('install_finished')
    assert "self.install_cancel_btn=button('Kurulumu durdur',self.cancel_install)" in method('preview_install')
