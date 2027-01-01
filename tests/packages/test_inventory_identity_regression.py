"""Installed inventory regression: distinct Appx package identities must survive."""
import json
import sys
import types
from unittest.mock import patch
from rundows import services


class EmptyRegistryKey:
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False


def test_appx_packages_with_same_display_name_are_not_collapsed():
    registry = types.SimpleNamespace(
        HKEY_LOCAL_MACHINE=1, HKEY_CURRENT_USER=2,
        OpenKey=lambda *args: EmptyRegistryKey(),
        EnumKey=lambda *args: (_ for _ in ()).throw(OSError("end")),
    )
    entries = [
        {"Name":"Example.App", "Version":"1.0", "Publisher":"Example",
         "PackageFullName":"Example.App_1.0_x64", "NonRemovable":False},
        {"Name":"Example.App", "Version":"1.0", "Publisher":"Example",
         "PackageFullName":"Example.App_1.0_arm64", "NonRemovable":False},
    ]
    result = types.SimpleNamespace(returncode=0, stdout=json.dumps(entries))
    with patch.object(services.sys, "platform", "win32"), \
         patch.dict(sys.modules, {"winreg":registry}), \
         patch.object(services.shutil, "which", return_value="powershell.exe"), \
         patch.object(services.subprocess, "run", return_value=result):
        inventory = services.installed_program_inventory()
    assert len(inventory) == 2
    assert {item["package_full_name"] for item in inventory} == {
        "Example.App_1.0_x64", "Example.App_1.0_arm64"
    }
