"""Dashboard operation counts are computed from recorded states only."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)

def method(name):
    return ast.unparse(next(node for node in ast.walk(TREE) if isinstance(node,ast.FunctionDef) and node.name==name))

def test_operation_summary_widget_and_live_refresh():
    assert "self.operation_summary=label('',10,muted=True)" in SOURCE
    code=method("refresh_operations")
    assert "self.operation_summary.setText(summary)" in code
    assert "self.operation_center.items" in code
    assert "'running'" in code and "'cancelling'" in code and "'queued'" in code
    assert "'success'" in code and "'failed'" in code

def test_summary_is_independent_of_visible_filter_and_bilingual():
    code=method("refresh_operations")
    assert code.index("self.operation_summary.setText(summary)") < code.index("filter_index =")
    assert "self.language == 'en'" in code
    assert "Running:" in code and "Devam eden:" in code
    assert "Queued:" in code and "Sırada:" in code
