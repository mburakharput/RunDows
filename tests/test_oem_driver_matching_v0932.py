"""OEM recommendations stay separate from WUA installable driver offers."""
import ast
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
MAIN=(ROOT/"main.py").read_text(encoding="utf-8")
DEVICE={"instance_id":r"PCI\VEN_8086&DEV_1234&SUBSYS_1000",
        "hardware_ids":r"PCI\VEN_8086&DEV_1234",
        "name":"Network device"}


def test_oem_recommendations_need_explicit_hardware_id():
    from rundows.services.drivers.oem import match_oem_recommendations
    result=match_oem_recommendations(
        [DEVICE],[{"title":"Network device","version":"5.0"}])
    assert result["matched"]==[]
    assert len(result["unmatched"])==1


def test_oem_recommendations_can_be_matched_but_not_auto_installed():
    from rundows.services.drivers.oem import match_oem_recommendations
    result=match_oem_recommendations(
        [DEVICE],[{"title":"Network device","hardware_id":DEVICE["hardware_ids"],
                  "version":"5.0"}])
    assert len(result["matched"])==1
    assert result["matched"][0]["verified"] is False
    assert result["unmatched"]==[]


def test_duplicate_hardware_ids_do_not_create_ambiguous_automatic_match():
    from rundows.services.drivers.oem import match_oem_recommendations
    same={**DEVICE,"instance_id":"other device"}
    result=match_oem_recommendations(
        [DEVICE,same],[{"title":"Unknown","hardware_id":DEVICE["hardware_ids"]}])
    assert not result["matched"]
    assert len(result["unmatched"])==1


def test_manufacturer_fallback_uses_pci_vendor_not_fuzzy_name():
    from rundows.services.drivers.sources import official_source_for_device
    info=official_source_for_device({
        "manufacturer":"unidentified",
        "hardware_ids":r"PCI\VEN_8086&DEV_1234",
    })
    assert info["name"]=="Intel Destek"
    assert info["url"].startswith("https://")


def test_oem_findings_are_in_noninstallable_table():
    ast.parse(MAIN)
    assert "self.all_oem_table=QTableWidget(0,4)" in MAIN
    assert "oem_diagnostics=result.get('oem_matches') or {}" in MAIN
    assert "Hiçbiri Windows Update kurulum kuyruğuna otomatik eklenmez." in MAIN
    assert "self.all_oem_table.setRowCount(0)" in MAIN


def test_bulk_scan_returns_separate_oem_diagnostics():
    from rundows.services.drivers import discovery as discovery
    report={"status":"scanned","recommendations":[
        {"title":"Adapter OEM","hardware_id":DEVICE["hardware_ids"],"version":"3.2"}]}
    with patch("rundows.services.drivers.discovery.device_inventory",return_value=[dict(DEVICE)]), \
         patch.object(discovery,"installed_driver_versions",return_value={}), \
         patch.object(discovery,"windows_update_driver_candidates",return_value=[]), \
         patch("rundows.services.drivers.discovery.scan_oem_driver_updates",return_value=report):
        results=discovery.windows_update_all_driver_candidates()
    assert results["candidates"]==0
    assert len(results["oem_matches"]["matched"])==1
    assert results["rows"][0]["candidate"] is None


def test_oem_multiple_hardware_ids_preserve_pci_usb_backslashes():
    from rundows.services.drivers.oem import match_oem_recommendations
    device={"instance_id":r"PCI\VEN_8086&DEV_1234",
            "hardware_ids":r"PCI\VEN_8086&DEV_1234" + "\n" + r"USB\VID_1234&PID_ABCD"}
    for hardware_id in (r"PCI\VEN_8086&DEV_1234", r"USB\VID_1234&PID_ABCD"):
        result=match_oem_recommendations(
            [device],[{"title":"OEM package","hardware_id":hardware_id}])
        assert len(result["matched"])==1
        assert result["matched"][0]["verified"] is False


def test_oem_near_match_does_not_override_exact_id_requirement():
    from rundows.services.drivers.oem import match_oem_recommendations
    result=match_oem_recommendations(
        [DEVICE],[{"title":"Network device","hardware_id":r"PCI\VEN_8086&DEV_12345"}])
    assert result["matched"]==[]
    assert len(result["unmatched"])==1
