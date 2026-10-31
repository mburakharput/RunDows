"""Driver operations must not query deleted Qt workers on repeated clicks."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)

def body(method):
    node=next(x for x in ast.walk(TREE) if isinstance(x,ast.FunctionDef) and x.name==method)
    return ast.get_source_segment(SOURCE,node)

def test_repeated_driver_package_scan_uses_busy_flag():
    code=body('run_driver_inline')
    assert "getattr(self,'_driver_inline_busy',False)" in code
    assert "self._driver_inline_busy=False" in code
    assert "self._driver_inline_task=None" in code
    assert "self._driver_inline_task.isRunning()" not in code

def test_repeated_device_scan_does_not_use_deleted_qthread():
    code=body('scan_devices')
    assert "getattr(self,'_devices_scan_busy',False)" in code
    assert "self.devices_worker=None" in code
    assert "self.devices_worker.isRunning()" not in code

def test_repeated_backup_inspection_does_not_use_deleted_qthread():
    code=body('review_driver_backup')
    assert "getattr(self,'_backup_inspection_busy',False)" in code
    assert "self._backup_inspection_busy=False" in code
    assert "self.backup_inspection_worker=None" in code
    assert "self.backup_inspection_worker.isRunning()" not in code

def test_backup_busy_check_precedes_folder_dialog():
    code=body('review_driver_backup')
    assert code.index("getattr(self,'_backup_inspection_busy',False)") < code.index('QFileDialog.getExistingDirectory')

def test_package_scan_does_not_clear_results_while_busy():
    code=body('inspect_drivers')
    assert code.index("getattr(self,'_driver_inline_busy',False)") < code.index('self.driver_packages_table.setRowCount(0)')

def test_driver_export_checks_busy_before_folder_dialog():
    code=body('backup_drivers')
    assert code.index("getattr(self,'_driver_inline_busy',False)") < code.index('QFileDialog.getExistingDirectory')
