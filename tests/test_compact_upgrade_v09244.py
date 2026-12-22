import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)
MAIN=next(n for n in TREE.body if isinstance(n,ast.ClassDef) and n.name=="Main")

def method(name):
    return next(n for n in MAIN.body if isinstance(n,ast.FunctionDef) and n.name==name)

def test_logo_embedded_in_program_column():
    code=ast.get_source_segment(SOURCE,method("render_upgrades"))
    assert "name_cell.setIcon(package_icon(item['id'],item['name']))" in code
    assert "table.setItem(i,1,name_cell)" in code
    assert "icon_cell" not in code
    assert "['Seç','Program','Paket kimliği','Mevcut sürüm','Yeni sürüm']" in SOURCE

def test_select_toggle_filters_only_visible_entries():
    code=ast.get_source_segment(SOURCE,method("toggle_all_visible_upgrades"))
    assert 'self.visible_upgrades()' in code
    assert 'difference_update(visible_ids)' in code
    assert 'update(visible_ids)' in code
    buttons=ast.get_source_segment(SOURCE,method("update_upgrade_selection_buttons"))
    assert 'Seçimi kaldır' in buttons and 'Tümünü seç' in buttons

def test_filter_uses_name_and_id():
    code=ast.get_source_segment(SOURCE,method("visible_upgrades"))
    assert "item['name']+' '+item['id']" in code
