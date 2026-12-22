"""Startup failure must be reported and release the serial queue."""
import ast
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)


def test_worker_start_exception_is_logged_and_releases_queue():
    method = next(node for node in ast.walk(TREE)
                  if isinstance(node, ast.FunctionDef) and node.name == "queue_operation_worker")
    source = ast.unparse(method)
    assert "except Exception as exc:" in source
    assert "self.operation_center.log(operation_id," in source
    assert "self.operation_center.update(operation_id, state='failed'" in source
    assert "self.operation_queue.finish(operation_id)" in source
    # The failure handler releases the slot only after updating the UI state.
    failed = source.index("self.operation_center.update(operation_id, state='failed'")
    released = source.index("self.operation_queue.finish(operation_id)", failed)
    assert failed < released
