"""Real Qt activity history selection survives translating and refreshing rows."""
import ast
from pathlib import Path
import pytest

SOURCE=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)

def method(name):
    return ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_history_identity_and_current_cell_preserved():
    code=method("refresh_localized_views")
    assert "self.history_table.currentRow()" in code
    assert "self.history_table.setCurrentCell(row, 0)" in code
    assert "entry.get('detail') == selected.get('detail')" in code
    assert "self.refresh_history()" in code

def test_qt_history_selection_after_reorder():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication,QTableWidget
    from main import Main
    app=QApplication.instance() or QApplication([])
    class Fake:
        def __init__(self):
            self.history_table=QTableWidget(2,4)
            self.visible_history=[
                {"date":"2026-01-01","type":"install","detail":"Chrome","status":"Tamamlandı"},
                {"date":"2026-01-02","type":"backup","detail":"Archive","status":"Başarılı"}]
            self.history_table.setCurrentCell(1,0)
            self.history_table.selectRow(1)
        def refresh_history(self):
            self.visible_history.reverse()
            self.history_table.setRowCount(2)
    fake=Fake()
    Main.refresh_localized_views(fake)
    assert fake.history_table.currentRow()==0
    assert fake.visible_history[0]["detail"]=="Archive"
