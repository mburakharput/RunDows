"""Windows Update Agent discovery must not install or invent hardware matches."""
import ast
from pathlib import Path
from unittest.mock import patch
import pytest

ROOT=Path(__file__).resolve().parents[2]
MAIN=(ROOT/"main.py").read_text(encoding="utf-8")


def test_driver_discovery_is_read_only_and_wired_to_ui():
    from rundows.services.drivers import discovery as mod
    ast.parse(MAIN)
    code=(ROOT/"rundows/services/drivers/discovery.py").read_text(encoding="utf-8")
    assert "IsInstalled=0 and IsHidden=0 and Type='Driver'" in code
    assert "UpdateDownloader" not in code and "UpdateInstaller" not in code
    assert "button('Windows Update adaylarını ara',self.search_selected_driver_updates)" in MAIN
    assert "worker=TaskWorker(windows_update_driver_candidates,dict(device))" in MAIN
    assert "'_driver_discovery_worker'" in MAIN


def test_only_exact_hardware_ids_match():
    from rundows.services.drivers.discovery import match_driver_candidates
    device={"hardware_ids":r"PCI\VEN_8086&DEV_1234" + "\n" + r"PCI\VEN_8086&DEV_ABCD"}
    items=[
        {"hardware_id":r"PCI\VEN_8086&DEV_1234","title":"A","version":"1"},
        {"hardware_id":r"PCI\VEN_8086&DEV_12345","title":"Wrong"},
        {"hardware_id":r"USB\VID_1234&PID_9999","title":"Wrong"},
        {"hardware_id":"","title":"Unknown"},
    ]
    found=match_driver_candidates(device,items)
    assert len(found)==1 and found[0]["title"]=="A"
    assert found[0]["source"]=="Windows Update"


def test_discovery_failure_is_not_silent():
    from rundows.services.drivers import discovery as mod
    class Fake:
        returncode=1
        stderr="Windows Update service unavailable"
        stdout=""
    with patch.object(mod.sys,"platform","win32"), patch.object(mod.subprocess,"run",return_value=Fake()):
        with pytest.raises(OSError,match="Windows Update"):
            mod.windows_update_driver_candidates({"hardware_ids":[]})
