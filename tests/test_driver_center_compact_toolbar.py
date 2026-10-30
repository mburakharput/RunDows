"""Driver center avoids duplicate large cards while retaining all actions."""
import ast
from pathlib import Path

source=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
tree=ast.parse(source)
method=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='drivers')
body=ast.get_source_segment(source,method)

def test_driver_center_does_not_show_large_duplicate_cards():
    assert "self.grid(l,[" not in body

def test_compact_driver_toolbar_retains_all_card_actions():
    for callback in ('self.scan_devices','self.inspect_drivers','self.backup_drivers','self.review_driver_backup'):
        assert callback in body
    assert "button('Aygıt ayrıntıları',self.focus_device_details)" not in body
    assert body.index("button('Donanımı tara / yenile'") < body.index("button('Sürücü paketlerini listele'") < body.index("button('Windows Update'")

def test_driver_center_keeps_package_and_update_links():
    for callback in ('self.open_windows_update','self.open_driver_catalog','self.inspect_drivers'):
        assert callback in body
