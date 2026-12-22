"""Friendly labels for remaining Store packages; unknown publishers stay honest."""
import pytest
from rundows.services import display_installed_name,display_installed_publisher

@pytest.mark.parametrize("name,label",[
    ("MicrosoftCorporationII.WinAppRuntimeSingleton","Windows App Runtime"),
    ("MicrosoftWindows.Client.WebExperience","Windows Web Experience Pack"),
    ("MicrosoftWindows.CrossDevice","Windows Cross Device Experience"),
    ("WinRAR.ShellExtension","WinRAR Shell Extension"),
])
def test_known_store_package_label(name,label):
    item={"name":name,"source":"Microsoft Store / Appx"}
    assert display_installed_name(item)==label
    assert item["name"]==name

def test_publisher_guid_not_misrepresented_as_company():
    item={"publisher":"50BDFD77-8903-4850-9FFE-123456789ABC"}
    assert display_installed_publisher(item)=="Yayıncı bilgisi belirtilmemiş"
    assert item["publisher"].startswith("50BDFD77")

def test_known_publisher_stays_unchanged():
    assert display_installed_publisher({"publisher":"Microsoft Corporation"})=="Microsoft Corporation"
