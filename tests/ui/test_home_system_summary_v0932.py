"""Home overview shows an edition/build and actual disk media types safely."""
import ast
import sys
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
DETAILS=(ROOT/"rundows/services/system/details.py").read_text(encoding="utf-8")

def test_summary_wired_into_existing_home_cards():
    ast.parse(SOURCE)
    assert "home_system_summary()" in SOURCE
    assert "'windows_version':home_summary.get('windows')" in SOURCE
    assert "'disk_detail':home_drive_summary()" in SOURCE
    assert "'processor':cpu_model_summary(" in SOURCE
    assert "self.dashboard_detail_cards.items()" in SOURCE

def test_summary_is_safe_outside_windows():
    from rundows.services.system import details as system_details
    with patch.object(system_details.sys,"platform","linux"):
        report=system_details.home_system_summary()
    assert report["storage"] == "Bilgi alınamadı"

def test_disk_media_and_capacity_are_normalized_without_identifiers():
    from rundows.services.system import details as system_details
    class Result:
        returncode=0
        stdout='[{"FriendlyName":"PrivateDiskName","MediaType":"SSD","Size":512110190592},{"MediaType":"HDD","Size":1000204886016}]'
    with patch.object(system_details.sys,"platform","win32"), patch.dict(sys.modules,{"winreg":None}), patch.object(system_details.subprocess,"run",return_value=Result()):
        report=system_details.home_system_summary()
    assert "SSD · 512 GB" in report["storage"]
    assert "HDD · 1000 GB" in report["storage"]
    assert "PrivateDiskName" not in report["storage"]

def test_cpu_generation_from_model_number():
    from rundows.services.system import details as system_details
    assert "9. nesil" in system_details.cpu_model_summary("Intel(R) Core(TM) i7-9750H CPU")
    assert "10. nesil" in system_details.cpu_model_summary("Intel Core i5-10300H")
    assert "11. nesil" in system_details.cpu_model_summary("Intel Core i7-11800H")
    assert "Ryzen" in system_details.cpu_model_summary("AMD Ryzen 7 5800H")

def test_home_drive_summary_non_windows():
    from rundows.services.system import details as system_details
    with patch.object(system_details.sys,"platform","linux"):
        assert system_details.home_drive_summary()=="Yalnızca Windows"
