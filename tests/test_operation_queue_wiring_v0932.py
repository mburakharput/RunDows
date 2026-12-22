"""Safeguard existing worker integration without opening Qt windows."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)

def method(name):
    return ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_worker_starts_pass_through_serial_queue():
    for name in ("preview_install","preview_upgrade","run_driver_inline"):
        assert "self.queue_operation_worker(" in method(name)
    queue_method=method("queue_operation_worker")
    assert "worker.finished.connect(" in queue_method
    assert "self.operation_queue.finish(operation_id)" in queue_method
    assert "self.operation_queue.submit(operation_id, start)" in queue_method
    assert "worker.start()" in queue_method

def test_queued_install_and_upgrade_can_cancel_before_start():
    install=method("cancel_install")
    upgrade=method("cancel_upgrade")
    assert "self.operation_queue.cancel_pending(self._install_operation_id)" in install
    assert "self.operation_queue.cancel_pending(self._upgrade_operation_id)" in upgrade
    assert "self.installer_worker.cancel()" in install
    assert "self.upgrade_worker.cancel()" in upgrade

def test_queue_tracking_preserves_existing_worker_classes():
    assert "InstallWorker(ids)" in method("preview_install")
    assert "UpgradeWorker(ids)" in method("preview_upgrade")
    assert "TaskWorker(operation, *args)" in method("run_driver_inline")
