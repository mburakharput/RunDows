"""Post-upgrade rescan occurs after worker actually finishes."""
import ast
from pathlib import Path

SRC=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SRC)
def body(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(SRC,node)

def test_rescan_is_connected_to_finished_signal():
    code=body('preview_upgrade')
    assert 'worker.finished.connect(finished)' in code
    assert 'self.upgrade_worker=None' in code
    assert 'worker.deleteLater()' in code
    assert code.index('self.upgrade_worker=None') < code.index('self.scan_updates()')

def test_completion_does_not_rescan_before_worker_finishes():
    assert 'self.scan_updates()' not in body('upgrade_finished')

def test_upgrade_busy_guards_scan_and_retry():
    for name in ('scan_updates','preview_upgrade','retry_failed_upgrades','update_upgrade_selection_buttons'):
        assert "getattr(self,'_upgrade_busy',False)" in body(name)
