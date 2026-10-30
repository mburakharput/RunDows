"""Driver backup inspection should not freeze the GUI."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)


def test_driver_backup_scans_in_background_worker():
    method=next(n for n in ast.walk(TREE)
                if isinstance(n,ast.FunctionDef) and n.name=='review_driver_backup')
    body=ast.unparse(method)
    assert 'TaskWorker(inspect_folder)' in body
    assert 'worker.succeeded.connect(completed)' in body
    assert 'worker.failed.connect(failed)' in body
    assert 'worker.start()' in body
    assert "getattr(self, '_backup_inspection_busy', False)" in body
    assert 'self._backup_inspection_busy = False' in body
    assert 'self.backup_inspection_worker = None' in body
    assert 'backup_inspection_worker.isRunning()' not in body


def test_driver_backup_keeps_confirmed_local_files_only():
    body=SOURCE.split('    def review_driver_backup(self):',1)[1].split('    def selected_driver_backup(self):',1)[0]
    assert 'list_backup_infs(root)' in body
    assert 'inspect_inf(p, root)' in ast.unparse(next(n for n in ast.walk(TREE)
        if isinstance(n,ast.FunctionDef) and n.name=='review_driver_backup'))
