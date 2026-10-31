"""Language changes keep user selection by record identity, not visual row number."""
import ast
from pathlib import Path
import pytest

MAIN=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(MAIN)

def method(name):
    return ast.unparse(next(n for n in ast.walk(TREE)
                            if isinstance(n,ast.FunctionDef) and n.name==name))

def test_identity_based_selection_is_used():
    source=method("refresh_localized_views")
    assert "selected.get('instance_id')" in source
    assert "device.get('instance_id')" in source
    assert "item['id'] == selected_id" in source
    assert "self.device_table.selectRow(row)" in source
    assert "self.upgrades_table.selectRow(row)" in source
    assert "scan_devices(" not in source
    assert "scan_updates(" not in source

def test_real_qt_tables_restore_selected_entities():
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication,QTableWidget
    from main import Main
    app=QApplication.instance() or QApplication([])
    class FakePage:
        def __init__(self):
            self.device_table=QTableWidget(2,1)
            self.upgrades_table=QTableWidget(2,1)
            self.visible_device_records=[
                {"instance_id":"PCI\\VEN_AAAA"},{"instance_id":"PCI\\VEN_BBBB"}]
            self.device_records=self.visible_device_records
            self.available_upgrades=[{"id":"Foo.First"},{"id":"Bar.Second"}]
            self.device_table.setCurrentCell(1,0)
            self.upgrades_table.setCurrentCell(1,0)
            self.device_table.selectRow(1)
            self.upgrades_table.selectRow(1)
            self.detail_calls=0
        def render_devices(self):
            self.visible_device_records=list(reversed(self.visible_device_records))
            self.device_table.setRowCount(2)
        def show_device_details(self):
            self.detail_calls+=1
        def visible_upgrades(self):
            return self.available_upgrades
        def render_upgrades(self):
            self.available_upgrades=list(reversed(self.available_upgrades))
            self.upgrades_table.setRowCount(2)
    fake=FakePage()
    Main.refresh_localized_views(fake)
    assert fake.device_table.currentRow()==0
    assert fake.upgrades_table.currentRow()==0
    assert fake.detail_calls==1
