"""Operation table readability and safe progress presentation checks."""
import ast
from pathlib import Path


SOURCE = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(SOURCE)


def test_operation_table_uses_queue_placeholder_and_tooltips():
    method = next(node for node in ast.walk(TREE)
                  if isinstance(node, ast.FunctionDef) and node.name == "refresh_operations")
    body = ast.unparse(method)
    assert "item.state == 'queued'" in body
    assert "progress_text" in body
    assert "'—'" in body
    assert "cell.setToolTip(item.name)" in body
    assert "cell.setToolTip(item.stage)" in body
    assert "cell.setToolTip(state_label(item.state, self.language))" in body


def test_operation_status_emphasis_does_not_change_actual_state():
    method = next(node for node in ast.walk(TREE)
                  if isinstance(node, ast.FunctionDef) and node.name == "refresh_operations")
    body = ast.unparse(method)
    assert "'failed', 'cancelled', 'cancelling'" in body
    assert "font.setBold(True)" in body
    assert "self.operation_center.update(" not in body
