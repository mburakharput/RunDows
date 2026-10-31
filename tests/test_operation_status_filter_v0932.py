"""Operation filters must not alter queue state or hide the unfiltered default."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)


def method(name):
    return ast.unparse(next(node for node in ast.walk(TREE) if isinstance(node,ast.FunctionDef) and node.name==name))


def test_operation_status_filter_is_connected_and_has_all_states():
    assert "self.operation_status_filter=QtComboBox()" in SOURCE
    assert "self.operation_status_filter.currentIndexChanged.connect(self.refresh_operations)" in SOURCE
    for name in ("Tümü", "Devam eden", "Sıradaki", "Başarılı", "Başarısız", "İptal edilen"):
        assert name in SOURCE


def test_filter_preserves_unfiltered_order_and_running_states():
    code=method("refresh_operations")
    assert "filter_index in groups" in code
    assert "{'running', 'cancelling'}" in code
    assert "{'failed'}" in code
    assert "ordered = [item for item in ordered if item.state in groups[filter_index]]" in code
    assert "old_id == item.id" in code
