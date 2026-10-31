"""Selection remembers the operation ID when status filters hide a row."""
import ast
from pathlib import Path

source=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
tree=ast.parse(source)

def method(name):
    return ast.unparse(next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_selection_is_bookmarked_on_explicit_table_selection():
    body=method("remember_operation_selection")
    assert "self._operation_selected_id" in body
    assert "self.refresh_operation_details()" in body
    assert "itemSelectionChanged.connect(self.remember_operation_selection)" in source

def test_filter_redraw_does_not_overwrite_hidden_selection():
    body=method("refresh_operations")
    assert "getattr(self, '_operation_selected_id', None)" in body
    assert "table.blockSignals(True)" in body
    assert "table.blockSignals(prior_signals)" in body
    assert "if old_id == item.id:" in body
    assert "table.setCurrentCell(row, 0)" in body
