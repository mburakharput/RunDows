"""Installed app view keeps unrelated source controls hidden and names readable."""
from pathlib import Path
import pytest
from rundows.services import display_installed_name

MAIN=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')


@pytest.mark.parametrize(('package','display'),[
    ('5319275A.WhatsAppDesktop','WhatsApp'),
    ('AppUp.IntelGraphicsExperience','Intel Graphics Experience'),
    ('Clipchamp.Clipchamp','Clipchamp'),
    ('CreativeTechnologyLtd.SoundBlasterConnect','Sound Blaster Connect'),
])
def test_store_aliases_preserve_original_package_data(package,display):
    item={'name':package,'source':'Microsoft Store / Appx','package_full_name':package+'_someversion'}
    assert display_installed_name(item)==display
    assert item['name']==package
    assert item['package_full_name'].startswith(package)


def test_only_inventory_controls_shown_in_installed_view():
    view=MAIN.split('    def change_installer_view(self, mode):',1)[1].split('    def open_installed_inventory(self):',1)[0]
    for name in ('install_actions','install_help','installed_note'):
        assert f"self.{name}.setVisible(mode!='Bilgisayarımda Yüklü Programlar')" in view
    assert "self.remote_note.setVisible(mode=='Arama Sonuçları')" in view
    assert "self.discovery_panel.setVisible(mode=='Arama Sonuçları')" in view
