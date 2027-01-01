"""Safety boundaries for opt-in Windows Update driver installation."""
import ast
from pathlib import Path
from unittest.mock import patch
import pytest

ROOT = Path(__file__).resolve().parents[2]
MAIN = (ROOT/"main.py").read_text(encoding="utf-8")
SCRIPT = (ROOT/"rundows/services/drivers/windows_update.py").read_text(encoding="utf-8")

UPDATE_ID = "12345678-1234-1234-1234-123456789abc"
DEVICE = {
    "instance_id": r"PCI\VEN_8086&DEV_1234&SUBSYS_0001",
    "hardware_ids": r"PCI\VEN_8086&DEV_1234",
    "name": "Example Device",
}
CANDIDATE = {
    "title": "Example Driver", "hardware_id": r"PCI\VEN_8086&DEV_1234",
    "update_id": UPDATE_ID, "revision": 3, "manufacturer": "Example", "version": "1.1",
}


def test_gui_requires_selection_and_explicit_install_approval():
    ast.parse(MAIN)
    ast.parse(SCRIPT)
    assert "button('Windows Update ile yükle',self.install_selected_windows_driver)" in MAIN
    assert "QInputDialog.getItem(" in MAIN
    assert "if QMessageBox.question(" in MAIN
    assert "QMessageBox.StandardButton.No" in MAIN
    assert "install_confirmed_wua_driver,(dict(device),dict(candidate),target)" in MAIN


@pytest.mark.parametrize("bad", [
    {**CANDIDATE, "update_id":"fake"},
    {**CANDIDATE, "revision":None},
    {**CANDIDATE, "revision":-1},
    {**CANDIDATE, "hardware_id":r"PCI\VEN_8086&DEV_12345"},
])
def test_reject_invalid_or_wrong_driver_before_side_effects(bad):
    from rundows.services.drivers.windows_update import check_update_request
    with pytest.raises(ValueError):
        check_update_request(DEVICE,bad)


def test_hardware_identity_normalizes_case():
    from rundows.services.drivers.windows_update import check_update_request
    request=check_update_request(DEVICE,{**CANDIDATE,"hardware_id":CANDIDATE["hardware_id"].lower()})
    assert request["revision"]==3
    assert request["update_id"]==UPDATE_ID


def test_backup_failure_blocks_network_and_install(tmp_path):
    from rundows.services.drivers import windows_update as mod
    folder=tmp_path/"backup"
    with patch.object(mod.sys,"platform","win32"), \
         patch.object(mod,"device_inventory",return_value=[DEVICE]), \
         patch.object(mod,"export_drivers",side_effect=OSError("backup failed")), \
         patch.object(mod,"_run_wua_install") as wua:
        with pytest.raises(OSError,match="backup failed"):
            mod.install_confirmed_wua_driver(DEVICE,CANDIDATE,folder)
        wua.assert_not_called()


def test_successful_wua_result_is_not_claimed_as_verified_version(tmp_path):
    from rundows.services.drivers import windows_update as mod
    def backup(folder):
        folder.mkdir(parents=True)
        (folder/"saved.inf").write_text("[Version]")
    with patch.object(mod.sys,"platform","win32"), \
         patch.object(mod,"device_inventory",return_value=[DEVICE]), \
         patch.object(mod,"export_drivers",side_effect=backup), \
         patch.object(mod,"_run_wua_install",return_value={
             "update_id":UPDATE_ID,"result":2,"item_result":2,"reboot_required":True
         }):
        result=mod.install_confirmed_wua_driver(DEVICE,CANDIDATE,tmp_path/"backup")
    assert result["reboot_required"] is True
    assert "ayrıca doğrulanmadı" in result["verification"]


def test_malformed_wua_result_is_rejected_not_success():
    from rundows.services.drivers import windows_update as mod
    class Fake:
        returncode=0
        stdout='{"result":2,"item_result":2,"update_id":"not-selected"}'
        stderr=""
    with patch.object(mod.subprocess,"run",return_value=Fake()):
        with pytest.raises(OSError,match="beklenmeyen"):
            mod._run_wua_install({"update_id":UPDATE_ID,"revision":3,
                                  "hardware_id":CANDIDATE["hardware_id"]})


def test_wua_com_uses_one_update_no_auto_reboot_or_unsigned_bypass():
    assert "$updates.Add($chosen)" in SCRIPT
    assert "CreateUpdateDownloader()" in SCRIPT
    assert "CreateUpdateInstaller()" in SCRIPT
    assert "DriverHardwareID" in SCRIPT
    assert "UpdateID" in SCRIPT
    assert "RevisionNumber" in SCRIPT
    assert "Restart-Computer" not in SCRIPT
    assert "bcdedit" not in SCRIPT
    assert "Disable" not in SCRIPT
