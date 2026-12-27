"""OEM source coverage must be truthful and scans must never install drivers."""
import ast
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]


def test_oem_scan_uses_read_only_commands():
    source=(ROOT/"rundows/services/drivers/oem.py").read_text(encoding="utf-8")
    ast.parse(source)
    assert '"/scan"' in source
    assert '"-updateType=driver"' in source
    assert '"/Action:List"' in source
    assert '"/Operation:Analyze"' in source
    assert '"/Action:Install"' not in source
    assert '"/applyUpdates"' not in source
    assert "shell=True" not in source


def test_source_coverage_does_not_claim_full_availability():
    from rundows.services.drivers.oem import official_coverage_status
    coverage=official_coverage_status()
    assert "Windows Update" in coverage
    assert "Microsoft Update Catalog" in coverage
    assert "Intel" in coverage and "NVIDIA" in coverage and "AMD" in coverage
    assert "API'si yok" in coverage["Microsoft Update Catalog"]


def test_unavailable_oem_is_not_marked_as_scanned():
    from rundows.services.drivers import oem as mod
    with patch.object(mod.sys,"platform","win32"), \
         patch.object(mod,"_oem_executable",return_value=None):
        result=mod.scan_oem_driver_updates("Dell Inc.")
    assert result["status"]=="not_installed"
    assert "taraması yapılmadı" in result["summary"]


def test_unrecognized_manufacturer_never_executes_binary():
    from rundows.services.drivers import oem as mod
    with patch.object(mod.sys,"platform","win32"), \
         patch.object(mod.subprocess,"run") as run:
        result=mod.scan_oem_driver_updates("Unrecognized vendor")
    assert result["status"]=="unsupported"
    run.assert_not_called()


def test_all_device_scan_includes_oem_and_coverage_without_invented_candidates():
    from rundows.services.drivers import discovery as scan
    device={"instance_id":r"PCI\VEN_8086&DEV_1234","hardware_ids":r"PCI\VEN_8086&DEV_1234"}
    with patch("rundows.services.drivers.discovery.device_inventory",return_value=[device]), \
         patch.object(scan,"installed_driver_versions",return_value={}), \
         patch.object(scan,"windows_update_driver_candidates",return_value=[]), \
         patch("rundows.services.drivers.discovery.scan_oem_driver_updates",
               return_value={"status":"not_installed","summary":"OEM not available"}):
        result=scan.windows_update_all_driver_candidates()
    assert result["candidates"]==0
    assert result["rows"][0]["candidate"] is None
    assert result["oem"]["status"]=="not_installed"
    assert "sources" in result


def test_full_scan_ui_explains_source_results():
    main=(ROOT/"main.py").read_text(encoding="utf-8")
    assert "result.get('oem')" in main
    assert "result.get('sources')" in main
    assert "official_source_for_device(device)" in main


def test_dell_scan_invokes_official_scan_only(tmp_path):
    from rundows.services.drivers import oem as mod
    path=tmp_path/"Program Files"/"Dell"/"CommandUpdate"/"dcu-cli.exe"
    path.parent.mkdir(parents=True)
    path.write_text("not executed; subprocess mocked")
    class Result:
        returncode=0
        stdout=""
        stderr=""
    with patch.object(mod.sys,"platform","win32"), \
         patch.object(mod,"_oem_executable",return_value=path), \
         patch.object(mod.subprocess,"run",return_value=Result()) as execute:
        result=mod.scan_oem_driver_updates("Dell Inc.")
    args=execute.call_args.args[0]
    assert "/scan" in args
    assert "-updateType=driver" in args
    assert not any("applyUpdates" in item for item in args)
    assert result["status"]=="scanned"


def test_hp_scan_lists_drivers_without_download_or_install(tmp_path):
    from rundows.services.drivers import oem as mod
    path=tmp_path/"HPImageAssistant.exe"
    path.write_text("subprocess mocked")
    class Result:
        returncode=0
        stdout=""
        stderr=""
    with patch.object(mod.sys,"platform","win32"), \
         patch.object(mod,"_oem_executable",return_value=path), \
         patch.object(mod.subprocess,"run",return_value=Result()) as execute:
        result=mod.scan_oem_driver_updates("HP")
    args=execute.call_args.args[0]
    assert "/Action:List" in args
    assert "/Category:Drivers" in args
    assert "/Action:Install" not in args
    assert "/Action:Download" not in args
    assert result["status"]=="scanned"


def test_oem_report_parser_extracts_named_driver_recommendations_only(tmp_path):
    from rundows.services.drivers.oem import parse_oem_recommendations
    xml=tmp_path/"Recommendations.xml"
    xml.write_text(
        "<Results><Recommendation><Name>Intel Network Adapter</Name>"
        "<DriverVersion>3.2.1</DriverVersion></Recommendation>"
        "<Recommendation><Description>Unnamed entry</Description></Recommendation>"
        "</Results>",encoding="utf-8")
    entries=parse_oem_recommendations(tmp_path)
    assert entries[0]["title"]=="Intel Network Adapter"
    assert entries[0]["version"]=="3.2.1"
    assert entries[0]["status"].startswith("OEM önerisi")


def test_oem_report_parser_ignores_malformed_xml_and_unknown_nodes(tmp_path):
    from rundows.services.drivers.oem import parse_oem_recommendations
    (tmp_path/"bad.xml").write_text("<broken")
    (tmp_path/"unrelated.xml").write_text("<Root><Name>Not an update</Name></Root>")
    assert parse_oem_recommendations(tmp_path)==[]
