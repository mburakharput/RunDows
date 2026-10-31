"""Non-blocking regression checks for shutdown and worker ownership."""
import ast
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)

def method(name):
    return ast.unparse(next(node for node in ast.walk(TREE)
                            if isinstance(node, ast.FunctionDef) and node.name == name))

def test_close_event_guards_running_threads():
    code = method("closeEvent")
    assert "worker.isRunning()" in code
    assert "event.ignore()" in code
    assert "self.findChildren(QThread)" in code
    assert "super().closeEvent(event)" in code
    assert code.index("event.ignore()") < code.index("super().closeEvent(event)")

def test_worker_reference_retained_until_finished():
    code = method("retain_worker")
    assert "self._retained_workers.add(worker)" in code
    assert "worker.finished.connect(" in code
    assert "self._retained_workers.discard(w)" in code

def test_updater_waits_for_thread_exit_before_quit():
    code = method("on_self_update_result")
    assert "worker.isRunning()" in code
    assert "worker.finished.connect(" in code
    assert "QApplication.instance().quit()" in code
