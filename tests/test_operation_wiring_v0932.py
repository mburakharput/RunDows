"""Safe static regressions for shared operation center UI integration."""
import ast
from pathlib import Path

SRC=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SRC)

def body(name):
    return ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_existing_workers_remain_in_place():
    assert "InstallWorker(ids)" in body("preview_install")
    assert "UpgradeWorker(ids)" in body("preview_upgrade")
    assert "subprocess.Popen(cmd" in body("uninstall_selected_installed")
    assert "TaskWorker(operation, *args)" in body("run_driver_inline")

def test_all_four_operation_types_are_tracked():
    assert "self.operation_begin('install'" in body("preview_install")
    assert "self.operation_begin('upgrade'" in body("preview_upgrade")
    assert "self.operation_begin('uninstall'" in body("uninstall_selected_installed")
    assert "self.operation_begin('driver'" in body("run_driver_inline")
    assert "self.operation_finish(" in body("install_finished")
    assert "self.operation_finish(" in body("upgrade_finished")

def test_user_can_request_cancel_on_existing_safe_workers():
    assert "self.installer_worker.cancel()" in body("cancel_install")
    assert "self.upgrade_worker.cancel()" in body("cancel_upgrade")
    assert "İptal isteği gönderildi" in body("cancel_install")
    assert "İptal isteği gönderildi" in body("cancel_upgrade")

def test_failed_or_cancelled_downloads_preserved():
    install=body("install_finished")
    upgrade=body("upgrade_finished")
    assert "failure == 0" in install and "not aborted" in install
    assert "failed == 0" in upgrade and "not aborted" in upgrade
    assert "clear_owned_downloads(" in install and "clear_owned_downloads(" in upgrade

def test_optional_details_and_safe_export():
    code=body("build_page")
    assert "Teknik ayrıntıları göster" in code
    assert "operation_detail_toggle.toggled.connect" in code
    assert "operation_table.itemSelectionChanged.connect" in code
    assert "except OSError" in body("export_operation_details")

def test_legacy_log_widgets_are_redacted():
    assert "self.install_log.append(redact(line))" in body("preview_install")
    assert "self.upgrade_log.append(redact(line))" in body("preview_upgrade")

def test_cancelled_or_failed_work_does_not_fake_full_progress():
    code=body("operation_finish")
    assert "progress = 100 if state == 'success' else None" in code

def test_uninstall_launch_is_not_reported_as_confirmed_success():
    assert "state='launched'" in body("uninstall_selected_installed")
    assert "self.operation_finish(" not in body("uninstall_selected_installed")

def test_active_and_queued_items_precede_completed_rows():
    code=body("refresh_operations")
    assert "item.state not in ('running', 'cancelling')" in code
    assert "item.state != 'queued'" in code
    assert "table.setRowCount(len(ordered))" in code

def test_cancel_state_updated_before_final_worker_result():
    assert "state='cancelling'" in body("cancel_install")
    assert "state='cancelling'" in body("cancel_upgrade")
    assert "self.operation_finish(" in body("install_finished")
    assert "self.operation_finish(" in body("upgrade_finished")
