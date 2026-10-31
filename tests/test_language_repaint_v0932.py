"""Language switching redraws cached data without starting system scans."""
import ast
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)

def method(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.unparse(node)

def test_language_change_refreshes_cached_views_only():
    code=method("set_language")
    assert "self.refresh_localized_views()" in code
    repaint=method("refresh_localized_views")
    for method_name in ("refresh_history", "render_devices", "render_upgrades"):
        assert "self."+method_name+"()" in repaint
    for forbidden in ("scan_devices(", "scan_updates(", "scan_catalog_installed("):
        assert forbidden not in repaint

def test_qt_language_switch_repaints_history_and_does_not_scan(monkeypatch):
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication, QTableWidget, QLineEdit, QComboBox
    from main import Main
    # Startup timers must not launch icon/network QThreads from a UI-only test.
    monkeypatch.setattr(Main, "auto_fetch_icons", lambda self: None)
    monkeypatch.setattr(Main, "queue_logos", lambda self, entries: None)
    monkeypatch.setattr(Main, "start_dynamic_logos", lambda self: None)
    app=QApplication.instance() or QApplication([])
    win=Main()
    try:
        monkeypatch.setattr("main.load_events",lambda: [{"date":"2026-10-31","type":"drivers","detail":"Sürücü yedeği","status":"Tamamlandı"}])
        win.history_search.setText("")
        win.history_filter.setCurrentIndex(0)
        win.set_language("en")
        assert win.history_table.item(0,1).text()=="Drivers"
        assert win.history_table.item(0,3).text()=="Completed"
        win.set_language("tr")
        assert win.history_table.item(0,1).text()=="drivers"
        assert win.history_table.item(0,3).text()=="Tamamlandı"
    finally:
        win.close()
