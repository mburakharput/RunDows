from rundows.services import filter_installed_inventory, installed_source_counts, installed_source_kind
from pathlib import Path

items = [
    {'name':'WhatsApp','source':'Microsoft Store / Appx','version':'1'},
    {'name':'7-Zip','source':'Windows kayıtları · Tüm kullanıcılar','version':'26'},
    {'name':'Firefox','source':'Windows kayıtları · Geçerli kullanıcı','version':'1'},
]

def test_count_and_filter():
    assert installed_source_counts(items)=={'all':3,'store':1,'desktop':2,'system':0}
    assert [x['name'] for x in filter_installed_inventory(items,'store')]==['WhatsApp']
    assert [x['name'] for x in filter_installed_inventory(items,'desktop')]==['7-Zip','Firefox']
    assert [x['name'] for x in filter_installed_inventory(items,'all','ZIP')]==['7-Zip']

def test_source_is_provenance_not_download_guarantee():
    assert installed_source_kind(items[0])=='store'
    assert installed_source_kind(items[1])=='desktop'

def test_ui_wires_tabs():
    source=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf8')
    assert 'set_installed_source_filter' in source
    assert "('store','Microsoft Store / Appx')" in source
    assert "('desktop','Store dışı')" in source
    assert 'filter_installed_inventory(self.installed_inventory,self.installed_source_filter,term)' in source
