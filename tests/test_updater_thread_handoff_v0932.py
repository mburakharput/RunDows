"""Self-update installer handoff must not quit before QThread finishes."""
import ast
from pathlib import Path

SRC=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SRC)

def method(name):
    return ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_updater_exit_waits_for_finished_signal():
    code=method("on_self_update_result")
    assert "os.startfile(str(installer))" in code
    assert "worker.finished.connect(" in code
    assert "worker.isRunning()" in code
    assert code.index("os.startfile(str(installer))") < code.index("worker.finished.connect(")
    assert "QApplication.instance().quit()" in code

def test_updater_failure_returns_without_quitting():
    code=method("on_self_update_result")
    assert "safe_failure_detail(exc)" in code
    assert "shutil.rmtree(installer.parent, ignore_errors=True)" in code
    assert "return" in code
