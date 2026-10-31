"""Driver restore steps may start a second worker only after the first is released."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
def method(name):
    return ast.get_source_segment(SOURCE,next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_driver_worker_releases_busy_flag_before_chaining_next_step():
    code=method('run_driver_inline')
    finished=code.split('def finished():',1)[1]
    assert finished.index('self._driver_inline_busy=False') < finished.index("on_success(outcome['result'])")
    assert "if outcome['succeeded']:" in finished
    assert "worker.finished.connect(finished)" in code

def test_restore_keeps_device_match_and_explicit_confirmation():
    code=method('restore_selected_driver_backup')
    assert 'match_connected_hardware(' in code
    assert 'QMessageBox.question(' in code
    assert "self.run_driver_inline('Donanım uygunluk kontrolü'" in code
    assert "self.run_driver_inline('Onaylı sürücü kurulumu'" in code
