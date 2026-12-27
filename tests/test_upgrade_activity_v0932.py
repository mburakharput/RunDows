"""Upgrade UI reports meaningful stages without claiming guessed download progress."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MAIN=(ROOT/"main.py").read_text(encoding="utf-8")

def test_upgrade_panel_keeps_technical_log_hidden_by_default():
    assert "self.upgrade_log.setVisible(False)" in MAIN
    assert "self.upgrade_activity=QTextEdit()" in MAIN
    assert "self.upgrade_activity.setReadOnly(True)" in MAIN
    assert "self.upgrade_toggle_btn=button('Teknik bilgiler',self.toggle_upgrade_details)" in MAIN
    assert "self.upgrade_worker.output.connect(lambda line:self.upgrade_log.append(redact(line)))" in MAIN
    assert "self.upgrade_activity.clear()" in MAIN
    assert "self.upgrade_activity.append('SONUÇ: '" in MAIN

def test_upgrade_event_recognition_and_no_fake_transfer_percent():
    from rundows.operations.upgrade_feedback import upgrade_event, visible_download_progress
    assert upgrade_event("Downloading https://example.com/installer.msi")[0]=="download"
    assert upgrade_event("Successfully verified installer hash")[0]=="verify"
    assert upgrade_event("Starting package install...")[0]=="install"
    kind,msg=upgrade_event("Installer failed with exit code: 1618")
    assert kind=="failure" and "başka bir kurulum" in msg
    assert visible_download_progress("19% · genel ilerleme (aşama tahmini)") is None
    assert visible_download_progress("Downloading 42%") == 42
    assert upgrade_event("Microsoft is not responsible for third-party packages.") is None

def test_stage_and_package_progress_are_distinct():
    assert "self.upgrade_progress.setTextVisible(False)" in MAIN
    assert "self.upgrade_percent_label=label('%0',19,True)" in MAIN
    assert "self.upgrade_progress_caption=label('Genel işlem ilerlemesi · aşama tahmini',10,muted=True)" in MAIN
    assert "self.upgrade_percent_label.setText(f'%{percent}')" in MAIN
    assert "self.upgrade_progress_caption.setText(f'{index}/{total} paket · aşama tahmini')" in MAIN
    assert "self.upgrade_download_label.setText(f'İndirme: %{transfer} (Winget tarafından bildirildi)')" in MAIN
    assert "self.upgrade_activity.append(f'[{index}/{total}] {pid} · Güncelleme başlatılıyor')" in MAIN

def test_compact_activity_and_separate_technical_details():
    assert "self.upgrade_activity.setMinimumHeight(68);self.upgrade_activity.setMaximumHeight(82)" in MAIN
    assert "self.upgrade_log.setVisible(False)" in MAIN
    assert "self.upgrade_toggle_btn.setText('Teknik bilgileri gizle' if shown else 'Teknik bilgiler')" in MAIN
    assert "self.upgrade_panel_layout.addWidget(self.upgrade_activity)" in MAIN
    assert "self.upgrade_panel_layout.addWidget(self.upgrade_log)" in MAIN

def test_finished_upgrade_collapses_logs_without_losing_them():
    assert "self.upgrade_log.setFixedHeight(105)" in MAIN
    assert "self.upgrade_activity_toggle_btn=button('İşlem günlüğünü gizle',self.toggle_upgrade_activity)" in MAIN
    assert "def toggle_upgrade_activity(self):" in MAIN
    completed=MAIN.split("    def upgrade_finished(self,ok,failed,aborted):",1)[1].split("    def placeholder_table(",1)[0]
    assert "if not failed and not aborted:" in completed
    assert "self.upgrade_activity.hide()" in completed
    assert "self.upgrade_log.hide()" in completed
    assert "self.upgrade_activity_toggle_btn.setText('İşlem günlüğünü göster')" in completed
    assert "self.upgrade_activity.clear()" not in completed

def test_driver_source_disclosure_is_not_automatic_update_claim():
    assert "Güncelleme kaynakları: Windows Update, Microsoft Update Catalog" in MAIN
    assert "otomatik güncelleme bulunduğu anlamına gelmez." in MAIN
    for action in ("self.open_windows_update", "self.open_driver_catalog",
                   "self.open_selected_device_catalog", "self.open_selected_device_support"):
        assert action in MAIN


def test_activity_copy_button_keeps_logs_accessible_after_collapse():
    assert "self.upgrade_copy_btn=button('Günlüğü kopyala',self.copy_upgrade_activity)" in MAIN
    assert "def copy_upgrade_activity(self):" in MAIN
    method=MAIN.split("    def copy_upgrade_activity(self):",1)[1].split("    def toggle_upgrade_activity(self):",1)[0]
    assert "self.upgrade_activity.toPlainText()" in method
    assert "QApplication.clipboard().setText(contents)" in method
    assert "if contents.strip():" in method
    assert "self.upgrade_activity.clear()" not in method
