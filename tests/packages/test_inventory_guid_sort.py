"""Sort unresolved GUID app entries after normally named applications."""
from rundows.services import filter_installed_inventory, display_installed_name

def test_guid_names_follow_alphabetical_app_names():
    items=[
        {"name":"1527c705-839a-4832-9118-54d48d6a0c89","source":"Microsoft Store / Appx"},
        {"name":"AdGuardVPN","source":"Windows kayıtları"},
        {"name":"Clipchamp.Clipchamp","source":"Microsoft Store / Appx"},
        {"name":"7-Zip","source":"Windows kayıtları"},
    ]
    names=[display_installed_name(x) for x in filter_installed_inventory(items)]
    assert names==["7-Zip","AdGuardVPN","Clipchamp","1527c705-839a-4832-9118-54d48d6a0c89"]

def test_adobe_appx_friendly_name_keeps_package_id():
    item={"name":"AdobeAcrobatDCCoreApp","source":"Microsoft Store / Appx"}
    assert display_installed_name(item)=="Adobe Acrobat Core"
    assert item["name"]=="AdobeAcrobatDCCoreApp"
