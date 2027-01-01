"""New driver update path must refuse unsigned, unmatched and unbacked installs."""
import ast
from pathlib import Path
from unittest.mock import patch
import pytest

ROOT=Path(__file__).resolve().parents[2]
SOURCE=(ROOT/"main.py").read_text(encoding="utf-8")


def test_driver_ui_starts_only_with_explicit_user_consent():
    ast.parse(SOURCE)
    assert "button('Doğrulanmış INF seç ve güncelle',self.begin_verified_driver_update,True)" in SOURCE
    assert "worker=TaskWorker(inspect_candidate,Path(inf),dict(device))" in SOURCE
    assert "QMessageBox.StandardButton.No" in SOURCE
    assert "backup_then_install,(candidate,target)" in SOURCE
    assert "'_driver_update_worker'" in SOURCE


@pytest.fixture
def candidate_files(tmp_path):
    inf=tmp_path/"driver.inf"
    inf.write_text("[Version]\nSignature=\"$WINDOWS NT$\"\nCatalogFile=driver.cat\n[Models]\n%Device%=Install,PCI\\VEN_8086&DEV_1234\n",encoding="utf-8")
    (tmp_path/"driver.cat").write_bytes(b"demo catalog")
    device={"instance_id":r"PCI\VEN_8086&DEV_1234&SUBSYS_0001",
            "hardware_ids":r"PCI\VEN_8086&DEV_1234"}
    return inf,device


def test_unmatched_inf_is_rejected_before_signature_check(candidate_files):
    from rundows.services.drivers import workflow as workflow
    inf,device=candidate_files
    device["hardware_ids"]=r"PCI\VEN_1234&DEV_9999"
    device["instance_id"]=r"PCI\VEN_1234&DEV_9999"
    with patch.object(workflow.sys,"platform","win32"):
        with pytest.raises(ValueError,match="eşleşmiyor"):
            workflow.inspect_candidate(inf,device,signature_checker=lambda _:True)


def test_unsigned_catalog_is_rejected(candidate_files):
    from rundows.services.drivers import workflow as workflow
    inf,device=candidate_files
    with patch.object(workflow.sys,"platform","win32"):
        with pytest.raises(ValueError,match="imzası"):
            workflow.inspect_candidate(inf,device,signature_checker=lambda _:False)


def test_valid_candidate_reports_evidence_without_installing(candidate_files):
    from rundows.services.drivers import workflow as workflow
    inf,device=candidate_files
    with patch.object(workflow.sys,"platform","win32"),patch.object(workflow,"install_matched_inf") as install:
        record=workflow.inspect_candidate(inf,device,signature_checker=lambda _:True)
    assert record["matches"]
    assert record["verified_catalogs"]
    install.assert_not_called()


def test_backup_failure_never_reaches_driver_install(candidate_files,tmp_path):
    from rundows.services.drivers import workflow as workflow
    inf,device=candidate_files
    with patch.object(workflow.sys,"platform","win32"):
        candidate=workflow.inspect_candidate(inf,device,signature_checker=lambda _:True)
        with patch.object(workflow,"device_inventory",return_value=[device]), \
             patch.object(workflow,"verify_catalog_signature",return_value=True), \
             patch.object(workflow,"export_drivers",side_effect=OSError("backup failed")), \
             patch.object(workflow,"install_matched_inf") as install:
            with pytest.raises(OSError,match="backup failed"):
                workflow.backup_then_install(candidate,tmp_path/"backup")
            install.assert_not_called()


def test_catalog_must_be_referenced_by_inf(candidate_files):
    from rundows.services.drivers import workflow as workflow
    inf,device=candidate_files
    inf.write_text(inf.read_text().replace("CatalogFile=driver.cat", "CatalogFile=absent.cat"))
    with patch.object(workflow.sys,"platform","win32"):
        with pytest.raises(ValueError,match="kataloğu"):
            workflow.inspect_candidate(inf,device,signature_checker=lambda _:True)


def test_hardware_id_prefix_collision_is_not_a_match(candidate_files):
    from rundows.services.drivers import workflow as workflow
    inf,device=candidate_files
    device["hardware_ids"]=r"PCI\VEN_8086&DEV_12345"
    device["instance_id"]=r"PCI\VEN_8086&DEV_12345"
    with patch.object(workflow.sys,"platform","win32"):
        with pytest.raises(ValueError,match="eşleşmiyor"):
            workflow.inspect_candidate(inf,device,signature_checker=lambda _:True)


def test_inf_catalog_parser_ignores_other_sections_and_comments():
    from rundows.services.drivers.workflow import parse_inf_catalog_names
    sample = (
        "; header comment\\n[Version]\\n"
        "Signature=\"$WINDOWS NT$\"\\n"
        "CatalogFile=driver.cat ; signed package\\n"
        "CatalogFile.NTamd64=driver-x64.cat\\n"
        "[Manufacturer]\\nCatalogFile=unrelated.cat\\n"
    ).replace("\\n", "\n")
    assert parse_inf_catalog_names(sample) == ["driver.cat", "driver-x64.cat"]


def test_inf_catalog_parser_requires_version_section():
    from rundows.services.drivers.workflow import parse_inf_catalog_names
    assert parse_inf_catalog_names("[Manufacturer]\\nCatalogFile=driver.cat\\n") == []


def test_driver_result_distinguishes_command_success_from_version_change(candidate_files,tmp_path):
    from rundows.services.drivers import workflow as workflow
    inf,device=candidate_files
    target=tmp_path/"backup"
    def mock_backup(folder):
        folder.mkdir(parents=True)
        (folder/"existing.inf").write_text("[Version]")
    with patch.object(workflow.sys,"platform","win32"), \
         patch.object(workflow,"inspect_candidate",return_value={
             "inf":str(inf),"device_id":device["instance_id"],
             "matches":[r"PCI\VEN_8086&DEV_1234"],
             "verified_catalogs":[str(tmp_path/"driver.cat")]
         }), \
         patch.object(workflow,"device_inventory",side_effect=[[device],[device]]), \
         patch.object(workflow,"export_drivers",side_effect=mock_backup), \
         patch.object(workflow,"install_matched_inf",return_value="Driver package added") as install:
        result=workflow.backup_then_install({
            "inf":str(inf),"device_id":device["instance_id"],
            "matches":[r"PCI\VEN_8086&DEV_1234"]
        },target)
    install.assert_called_once()
    assert "henüz" in result["verification"]
    assert result["backup"]==str(target)


def test_driver_failure_and_postinstall_status_wired_to_visible_device_panel():
    assert "def run_driver_inline(self, heading, operation, args, on_success, on_failure=None):" in SOURCE
    assert "on_failure(message)" in SOURCE
    assert "def install_failed(message):" in SOURCE
    assert "backup_then_install,(candidate,target),installed,install_failed" in SOURCE
    assert "result.get('verification','Sürücü sürümünü doğrulayın.')" in SOURCE
