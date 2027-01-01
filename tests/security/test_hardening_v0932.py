"""RunDows 0.9.32 hardening regressions."""
import ast
import re
from pathlib import Path
from unittest.mock import patch

from rundows.utils import device as device_presentation

ROOT = Path(__file__).resolve().parents[2]
MAIN = (ROOT / "main.py").read_text(encoding="utf-8")
TREE = ast.parse(MAIN)


def body(name):
    method = next(n for n in ast.walk(TREE)
                  if isinstance(n, ast.FunctionDef) and n.name == name)
    return ast.unparse(method)


def test_generic_worker_cleanup_never_resets_driver_inspection():
    code = body("start_task")
    assert "self._active_task is worker" in code
    assert "self._active_task = None" in code
    assert "self._task_dialog = None" in code
    assert "self._backup_inspection_busy" not in code
    assert "self.backup_inspection_worker" not in code


def test_device_detail_translation_and_identity_preservation():
    device = {"name": "Realtek Audio", "instance_id": "HDAUDIO\\FUNC_01",
              "manufacturer": "Realtek", "status": "OK"}
    with patch.object(device_presentation, "device_type_label", return_value="Ses"):
        text = device_presentation.format_device_details(device, "en")
        turkish = device_presentation.format_device_details(device, "tr")
    assert "Device type: " in text
    assert "Device: Realtek Audio" in text
    assert "Device instance ID: HDAUDIO\\FUNC_01" in text
    assert "Manufacturer: Realtek" in text
    assert "Aygıt türü: Ses" in turkish
    assert "format_device_details(d, self.language)" in body("show_device_details")


def test_failed_update_launch_cleans_verified_downloads():
    code = body("on_self_update_result")
    assert "shutil.rmtree(installer.parent, ignore_errors=True)" in code
    assert "verify_installer(" in code
    assert code.index("verify_installer(") < code.index("os.startfile(")
    assert "QApplication.instance().quit()" in code


def test_qt_widget_structure_and_package_integrity():
    assert "self.device_details.setPlainText(format_device_details" in MAIN
    assert re.search(r"self\._active_task\s*=\s*self\.retain_worker\(TaskWorker\(operation, \*args\)\)", MAIN)


def test_qt_device_details_widget_renders_in_both_languages():
    """Qt smoke test: genuine widget text rather than source-only assertions."""
    import os
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    import pytest
    QtWidgets = pytest.importorskip("PySide6.QtWidgets")
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    editor = QtWidgets.QTextEdit()
    editor.setReadOnly(True)
    with patch.object(device_presentation, "device_type_label", return_value="Ses"):
        english = device_presentation.format_device_details({"name": "Realtek Audio"}, "en")
        turkish = device_presentation.format_device_details({"name": "Realtek Audio"}, "tr")
    editor.setPlainText(english)
    assert editor.toPlainText().startswith("Device type:")
    editor.setPlainText(turkish)
    assert editor.toPlainText().startswith("Aygıt türü:")
    editor.close()


def test_shutdown_refuses_to_destroy_live_threads():
    code=body("closeEvent")
    assert "worker.isRunning()" in code
    assert "event.ignore()" in code
    assert "super().closeEvent(event)" in code
    assert "worker.terminate()" not in code
    assert "worker.wait()" not in code


def test_safe_shutdown_message_is_localized():
    from rundows.localization.i18n import translate
    assert translate("İşlem devam ediyor", "en") == "Operation in progress"
    assert "cannot close" in translate(
        "Devam eden işlemler bitmeden RunDows kapatılamaz. İşlem tamamlanınca tekrar deneyin.", "en")


def test_result_signal_does_not_release_running_qthread():
    """Strong references survive result callbacks until QThread.finished."""
    code=body("retain_worker")
    assert "self._retained_workers.add(worker)" in code
    assert "worker.finished.connect(" in code
    assert "self._retained_workers.discard(w)" in code
    assert "worker.setParent(self)" in code
    for worker in ("self_update_worker", "icon_worker", "dynamic_logo_worker",
                   "remote_search_worker", "inventory_worker", "devices_worker"):
        assert re.search(rf"self\.{worker}\s*=\s*self\.retain_worker\(", MAIN)


def test_update_successor_is_retained_during_modal_confirmation():
    code=body("on_self_update_found")
    assert "self.self_update_worker = self.retain_worker(" in code
