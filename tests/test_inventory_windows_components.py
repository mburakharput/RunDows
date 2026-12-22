"""Windows Appx system safety and readable display tests."""
import pytest
from rundows.services import (display_installed_publisher, display_installed_name,
                      installed_source_kind, possible_duplicate_names, uninstall_spec)

def app(name, full="Package_1.0_x64", publisher="CN=Microsoft Windows, O=Microsoft Corporation, L=Redmond"):
    return {"name":name,"version":"1.0","publisher":publisher,"source":"Microsoft Store / Appx",
            "package_full_name":full,"system":False}

def test_certificate_publisher_display():
    record=app("Microsoft.Windows.CloudExperienceHost")
    assert display_installed_publisher(record)=="Microsoft Corporation"
    assert record["publisher"].startswith("CN=Microsoft Windows")

@pytest.mark.parametrize("name",[
    "Microsoft.Windows.CloudExperienceHost",
    "Microsoft.NET.Native.Runtime.2.2",
    "Microsoft.AAD.BrokerPlugin",
    "Microsoft.AccountsControl",
])
def test_windows_internal_appx_protected(name):
    record=app(name)
    assert installed_source_kind(record)=="system"
    with pytest.raises(ValueError):
        uninstall_spec(record)

def test_genuine_store_app_stays_available():
    record=app("5319275A.WhatsAppDesktop","5319275A.WhatsAppDesktop_2.0_x64")
    assert installed_source_kind(record)=="store"
    assert display_installed_name(record)=="WhatsApp"

def test_appx_different_versions_not_marked_as_duplicates():
    a=app("Microsoft.NET.Native.Runtime.2.2","NET_2.2_x64")
    b=app("Microsoft.NET.Native.Runtime.2.2","NET_2.2_arm64")
    assert possible_duplicate_names([a,b])==set()

def test_guids_not_guessed():
    record=app("c5e2524a-ea46-4f87-84f1-6a9465d9d515")
    assert display_installed_name(record)==record["name"]
