from pathlib import Path

def test_one_logo_in_installed_name():
    text=(Path(__file__).resolve().parents[2]/'main.py').read_text(encoding='utf-8')
    assert 'self.catalog.setColumnHidden(1,True)' in text
    assert 'name.setIcon(installed_program_icon(p))' in text
    assert 'self.catalog.item(i,2).setIcon(package_icon(pid,name))' in text
    assert "self.catalog.setCellWidget(i,1,ico)" not in text

def test_registry_icon_is_collected():
    text=(Path(__file__).resolve().parents[2]/'rundows/services/inventory/registry.py').read_text(encoding='utf-8')
    assert "'display_icon':read(sub,'DisplayIcon')" in text.replace(' ', '')
