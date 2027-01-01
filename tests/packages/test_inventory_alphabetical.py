"""Installed applications are sorted by visible names, not technical package IDs."""
from rundows.services import display_installed_name, installed_display_sort_key, filter_installed_inventory

def record(name, friendly=None):
    return {"name":name,"display_name":friendly or "",
            "source":"Microsoft Store / Appx","version":"1.0"}

def test_friendly_store_display_names_sort_instead_of_package_ids():
    items=[record("MicrosoftCorporationII.WinAppRuntime.Main.2"),
           record("5319275A.WhatsAppDesktop"),record("Microsoft.Paint"),
           record("Clipchamp.Clipchamp")]
    ordered=filter_installed_inventory(items)
    assert [display_installed_name(x) for x in ordered]==[
        "Clipchamp","Paint","WhatsApp","Windows App Runtime 2"]

def test_turkish_letters_have_stable_alphabetical_order():
    items=[{"name":name,"source":"Windows kayıtları"} for name in
           ["Üzüm","Şarkı","Çiçek","Işık","İzmir","Güneş","Örnek","Ceviz"]]
    assert [x["name"] for x in sorted(items,key=installed_display_sort_key)]==[
        "Ceviz","Çiçek","Güneş","Işık","İzmir","Örnek","Şarkı","Üzüm"]

def test_search_matches_displayed_name():
    items=[record("5319275A.WhatsAppDesktop")]
    assert len(filter_installed_inventory(items,term="whatsapp"))==1
