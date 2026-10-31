"""Install queue shows one completed result for each attempted Winget package."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
def method(name):
    return ast.get_source_segment(SOURCE,next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_worker_emits_package_result_after_attempt():
    worker=next(n for n in TREE.body if isinstance(n,ast.ClassDef) and n.name=='InstallWorker')
    code=ast.get_source_segment(SOURCE,worker)
    assert 'package_result=Signal(int,str,bool)' in code
    assert 'ret=None' in code
    assert 'self.package_result.emit(number,pid,ret==0 and not self.abort)' in code
    assert 'self.failed_packages.emit(failed_ids)' in code

def test_install_dialog_shows_completed_package_and_progress():
    code=method('preview_install')
    assert 'self.installer_worker.package_result.connect(self.show_install_package_result)' in code
    result=method('show_install_package_result')
    assert 'self.install_progress.setValue(number)' in result
    assert "'Başarılı' if succeeded else 'Başarısız'" in result
    assert 'self.install_log.append(' in result
