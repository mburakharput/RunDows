"""Self-update installer handoff must not quit before QThread finishes."""
import ast
from pathlib import Path

SRC=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SRC)

def method(name):
    return ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_updater_exit_drains_threads_through_normal_close_path():
    code=method("on_self_update_result")
    assert "launch_verified_installer(installer" in code
    assert "self.finish_self_update_shutdown()" in code
    assert "QApplication.instance().quit()" not in code
    shutdown=method("finish_self_update_shutdown")
    assert "worker.wait(0)" in shutdown
    assert "QTimer.singleShot(" in shutdown
    assert "self.close()" in shutdown

def test_updater_failure_returns_without_quitting():
    code=method("on_self_update_result")
    assert "safe_failure_detail(exc)" in code
    assert "shutil.rmtree(installer.parent, ignore_errors=True)" in code
    assert "return" in code
