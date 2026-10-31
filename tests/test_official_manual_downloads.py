"""Only curated HTTPS publisher pages appear as manual download options."""
import ast
from pathlib import Path
from urllib.parse import urlparse

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
entry=next(n for n in TREE.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='OFFICIAL_DOWNLOADS' for t in n.targets))
items=ast.literal_eval(entry.value)

def test_official_links_use_https_and_expected_domains():
    domains={'intel.com','amd.com','nvidia.com','videolan.org','7-zip.org','libreoffice.org','mozilla.org','brave.com','bitwarden.com','keepassxc.org','sumatrapdfreader.org','voidtools.com','getsharex.com','microsoft.com','handbrake.fr','audacityteam.org','obsproject.com','notepad-plus-plus.org','gimp.org','telegram.org','zoom.us'}
    assert len(items)>=3
    for name,publisher,url,category in items:
        parsed=urlparse(url)
        assert parsed.scheme=='https'
        assert parsed.hostname and (parsed.hostname in domains or any(parsed.hostname.endswith('.'+domain) for domain in domains))
        assert category in {'Araçlar','Verimlilik','Ofis','Güvenlik','İletişim','İnternet','Medya'}

def test_manual_download_entries_not_added_to_winget_selection():
    source=SOURCE.split('    def refresh_catalog(self',1)[1].split('    def update_install_selection_state(self)',1)[0]
    assert 'official_rows=' in source
    assert 'Resmî sayfayı aç' in source
    assert "QDesktopServices.openUrl(QUrl(link))" in source
    assert 'len(other_rows)+len(official_rows)' in source
    assert "self.catalog.setItem(index,0,QTableWidgetItem('—'))" in source

def test_manual_links_do_not_duplicate_curated_winget_programs():
    catalog_node=next(n for n in TREE.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CATALOG' for t in n.targets))
    catalog=ast.literal_eval(catalog_node.value)
    assert not ({row[0].casefold() for row in items} & {row[0].casefold() for row in catalog})
    source=SOURCE.split('    def refresh_catalog(self',1)[1].split('    def update_install_selection_state(self)',1)[0]
    assert "entry[0].casefold() not in {p[0].casefold() for p in CATALOG}" in source
