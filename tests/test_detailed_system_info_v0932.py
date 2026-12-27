"""Detailed inventory only exposes allowlisted fields and retains existing tools."""
import ast
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")
DETAILS=(ROOT/"rundows/services/system/details.py").read_text(encoding="utf-8")

def test_detailed_view_wired_into_existing_tools():
    ast.parse(SOURCE)
    ast.parse(DETAILS)
    for snippet in (
        "self.system_detail_view.setReadOnly(True)",
        "button('Ayrıntıları yenile',self.refresh_system_details)",
        "button('Bilgileri kopyala',self.copy_system_details)",
        "button('Ayrıntılı JSON raporu kaydet',self.export_system_details)",
        "button('Tüm sistem ayrıntılarını aç  →',lambda:self.switch(6))",
        "button('Sistem raporunu önizle',self.preview_report)",
    ):
        assert snippet in SOURCE

def test_inventory_disallows_identifiers_and_is_read_only():
    from rundows.services.system import details as system_details
    fields={key for vals in system_details._FIELDS.values() for key in vals}
    assert not fields.intersection({"SerialNumber","MACAddress","IPAddress","UserName","UUID","PNPDeviceID"})
    assert "Get-CimInstance" in DETAILS
    assert "Set-CimInstance" not in DETAILS
    assert "subprocess.run" in DETAILS

def test_report_formats_missing_data_and_non_windows():
    from rundows.services.system import details as system_details
    with patch.object(system_details.sys,"platform","linux"):
        report=system_details.detailed_system_report()
    assert "notice" in report
    assert "RunDows" in system_details.formatted_system_report(report)

def test_windows_inventory_only_exports_allowlisted_fields():
    from rundows.services.system import details as system_details
    sample={"cpu":[{"Name":"Processor","SerialNumber":"SENSITIVE","NumberOfCores":8}],
            "network":[{"Name":"Ethernet","MACAddress":"SENSITIVE"}]}
    with patch.object(system_details.sys,"platform","win32"), patch.object(system_details,"_powershell_inventory",return_value=sample):
        report=system_details.detailed_system_report()
    payload=str(report)
    assert "Processor" in payload and "Ethernet" in payload
    assert "SENSITIVE" not in payload
