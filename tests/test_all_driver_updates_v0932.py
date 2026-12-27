"""Bulk scan covers all devices and bulk install remains opt-in and backup-first."""
import ast
from pathlib import Path
from unittest.mock import patch
import pytest

ROOT=Path(__file__).resolve().parents[1]
MAIN=(ROOT/"main.py").read_text(encoding="utf-8")
DEVICE1={"instance_id":r"PCI\VEN_1111&DEV_0001","hardware_ids":r"PCI\VEN_1111&DEV_0001","name":"Adapter A"}
DEVICE2={"instance_id":r"PCI\VEN_2222&DEV_0002","hardware_ids":r"PCI\VEN_2222&DEV_0002","name":"Adapter B"}
UPDATE1={"update_id":"11111111-1111-1111-1111-111111111111","revision":1,
         "hardware_id":DEVICE1["hardware_ids"],"title":"Driver A","version":"2.0","manufacturer":"OEM"}
UPDATE2={"update_id":"22222222-2222-2222-2222-222222222222","revision":1,
         "hardware_id":DEVICE2["hardware_ids"],"title":"Driver B","version":"3.0","manufacturer":"OEM"}

def test_bulk_ui_selection_and_consent():
    ast.parse(MAIN)
    assert "button('Tüm sürücüleri kontrol et',self.scan_all_driver_updates,True)" in MAIN
    assert "button('Uygun adayları seç',self.select_all_driver_updates)" in MAIN
    assert "button('Seçilenleri indir ve kur',self.install_all_driver_updates,True)" in MAIN
    assert "worker=TaskWorker(windows_update_all_driver_candidates)" in MAIN
    assert "self.all_driver_log.setFixedHeight(105)" in MAIN
    assert "'_all_driver_install_worker'" in MAIN

def test_batch_scan_queries_windows_update_once_and_labels_unknown():
    from rundows.services.drivers import discovery as discovery
    searches=[]
    def fake_search(device):
        searches.append(device)
        return [UPDATE1]
    with patch("rundows.services.drivers.discovery.device_inventory",return_value=[dict(DEVICE1),dict(DEVICE2)]), \
         patch.object(discovery,"installed_driver_versions",return_value={
             DEVICE1["instance_id"].casefold():"1.0"}), \
         patch.object(discovery,"windows_update_driver_candidates",side_effect=fake_search):
        result=discovery.windows_update_all_driver_candidates()
    assert len(searches)==1
    assert result["devices"]==2
    assert result["candidates"]==1
    assert result["rows"][0]["candidate"]["update_id"]==UPDATE1["update_id"]
    assert result["rows"][0]["device"]["driver_version"]=="1.0"
    assert result["rows"][1]["candidate"] is None
    assert "üreticiyi kontrol" in result["rows"][1]["status"]

def test_bulk_rejects_duplicate_device_before_backup(tmp_path):
    from rundows.services.drivers import windows_update as mod
    with patch.object(mod.sys,"platform","win32"),patch.object(mod,"export_drivers") as backup:
        with pytest.raises(ValueError,match="birden fazla"):
            mod.install_confirmed_wua_batch([(DEVICE1,UPDATE1),(DEVICE1,UPDATE1)],tmp_path/"backup")
        backup.assert_not_called()

def test_bulk_backup_failure_prevents_every_install(tmp_path):
    from rundows.services.drivers import windows_update as mod
    with patch.object(mod.sys,"platform","win32"), \
         patch.object(mod,"device_inventory",return_value=[DEVICE1]), \
         patch.object(mod,"export_drivers",side_effect=OSError("backup failed")), \
         patch.object(mod,"_run_wua_install") as install:
        with pytest.raises(OSError,match="backup failed"):
            mod.install_confirmed_wua_batch([(DEVICE1,UPDATE1)],tmp_path/"backup")
        install.assert_not_called()

def test_bulk_stops_remaining_updates_after_reboot_required(tmp_path):
    from rundows.services.drivers import windows_update as mod
    def backup(folder):
        folder.mkdir(parents=True)
        (folder/"saved.inf").write_text("[Version]")
    with patch.object(mod.sys,"platform","win32"), \
         patch.object(mod,"device_inventory",return_value=[DEVICE1,DEVICE2]), \
         patch.object(mod,"export_drivers",side_effect=backup), \
         patch.object(mod,"_run_wua_install",return_value={"reboot_required":True}) as wua:
        result=mod.install_confirmed_wua_batch(
            [(DEVICE1,UPDATE1),(DEVICE2,UPDATE2)],tmp_path/"backup")
    assert wua.call_count==1
    assert result["reboot_required"] is True
    assert result["pending"]==1
    assert len(result["results"])==1
