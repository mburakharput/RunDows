"""Friendly Appx names and compact installed inventory view."""
from pathlib import Path
from rundows.services import display_installed_name, possible_duplicate_names

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')


def test_whatsapp_alias_does_not_change_original_identity():
    item={"name":"5319275A.WhatsAppDesktop","source":"Microsoft Store / Appx",
          "package_full_name":"5319275A.WhatsAppDesktop_2.0_x64"}
    assert display_installed_name(item)=="WhatsApp"
    assert item["name"]=="5319275A.WhatsAppDesktop"
    assert item["package_full_name"].startswith("5319275A.")


def test_unknown_appx_identity_is_not_guessed():
    assert display_installed_name({"name":"1527c705-839a-4832-9118-54d48d6a0c89",
                                   "source":"Microsoft Store / Appx"})=="1527c705-839a-4832-9118-54d48d6a0c89"


def test_duplicate_indicator_does_not_remove_records():
    items=[{"name":"AdGuardVPN","source":"Windows kayıtları","version":"2.10.2318"},
           {"name":"AdGuardVPN","source":"Windows kayıtları","version":"2.10.2318.0"}]
    assert "adguardvpn" in possible_duplicate_names(items)
    assert len(items)==2


def test_manual_logo_button_removed_and_search_panels_hidden():
    assert "button('Uygulama logolarını indir / yenile'" not in SOURCE
    assert "self.discovery_panel.setVisible(mode=='Arama Sonuçları')" in SOURCE
    assert "self.source_filter_panel.setVisible(mode=='Arama Sonuçları')" in SOURCE
    assert "self.discovery_panel.hide()" in SOURCE


def test_installed_view_uses_friendly_names():
    view=SOURCE.split("    def render_installed_inventory(self):",1)[1].split("    def uninstall_selected_installed(self):",1)[0]
    assert "display_installed_name(p)" in view
    assert "Olası tekrar" in view
