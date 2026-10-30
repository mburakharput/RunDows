"""Regression checks for the installed-inventory UI labels."""
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')


def test_installed_columns_match_values():
    section=SOURCE.split('    def render_installed_inventory(self):',1)[1].split('    def uninstall_selected_installed(self):',1)[0]
    assert "['Seç','Logo','Program','Yayıncı','Sürüm','Kayıt kaynağı']" in section
    assert "self.catalog.setItem(row,4,QTableWidgetItem(p.get('version','')))" in section


def test_source_details_remain_accessible_without_long_table_text():
    section=SOURCE.split('    def render_installed_inventory(self):',1)[1].split('    def uninstall_selected_installed(self):',1)[0]
    assert "source_label='Kayıt defteri · '+detail" in section
    assert 'source_item.setToolTip(' in section
    assert "group={'system':'Korunan / gizli kayıt'" in section


def test_other_views_restore_regular_catalog_headers():
    section=SOURCE.split('    def refresh_catalog(self,*_):',1)[1].split('    def render_installed_inventory(self):',1)[0]
    assert "['Seç','Logo','Program','Yayıncı','Paket kimliği / Sürüm','Kaynak / Bağlantı']" in section
