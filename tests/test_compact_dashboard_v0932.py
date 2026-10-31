"""The dashboard shows a compact summary while keeping advanced operations accessible."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)

def test_operation_details_collapsed_without_removing_features():
    assert "self.operation_expand_toggle=QCheckBox('İşlem ayrıntılarını göster')" in SOURCE
    assert "self.operation_expanded_area.setVisible(False)" in SOURCE
    assert "self.operation_expand_toggle.toggled.connect(self.operation_expanded_area.setVisible)" in SOURCE
    assert "expanded_layout.addWidget(self.operation_table)" in SOURCE
    assert "expanded_layout.addWidget(self.operation_status_filter)" in SOURCE
    assert "self.operation_table.setMaximumHeight(220)" in SOURCE
    assert "self.operation_detail_text.setMaximumHeight(160)" in SOURCE

def test_operation_features_still_wired():
    assert "self.operation_detail_toggle.toggled.connect(self.operation_detail_text.setVisible)" in SOURCE
    assert "self.operation_table.itemSelectionChanged.connect(self.remember_operation_selection)" in SOURCE
    assert "button('Kaydı kopyala',self.copy_operation_details)" in SOURCE
    assert "button('Kaydı dışa aktar',self.export_operation_details)" in SOURCE
    assert "opbox.addWidget(self.operation_summary)" in SOURCE
