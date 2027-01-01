"""Interactive Startup Inspector & Safe HKCU Post-Install Tweaks Dialog."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from rundows.services.system.startup import list_startup_entries
from rundows.services.system.tweaks import SAFE_TWEAKS, get_tweak_status, set_tweak


class MaintenanceDialog(QDialog):
    """Read-only startup entries viewer + safe, reversible HKCU tweaks."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('RunDows — Başlangıç & Hızlı Windows Ayarları')
        self.resize(860, 560)
        self._tweak_checks: dict[str, QCheckBox] = {}
        self._loading_tweaks = False

        layout = QVBoxLayout(self)
        tabs = QTabWidget()
        layout.addWidget(tabs, 1)

        # Tab 1: Startup Entries
        startup_tab = QWidget()
        s_layout = QVBoxLayout(startup_tab)
        s_layout.addWidget(QLabel(
            'Windows açılışında otomatik başlayan kayıt defteri (Run) ve Başlangıç klasörü öğeleri · Salt okunur.'
        ))
        self.startup_table = QTableWidget()
        self.startup_table.setColumnCount(3)
        self.startup_table.setHorizontalHeaderLabels(['Uygulama', 'Konum', 'Komut / Dosya'])
        self.startup_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.startup_table.setAlternatingRowColors(True)
        self.startup_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.startup_table.verticalHeader().hide()
        s_layout.addWidget(self.startup_table, 1)

        s_footer = QHBoxLayout()
        self.startup_count = QLabel('0 başlangıç öğesi')
        s_footer.addWidget(self.startup_count)
        s_footer.addStretch()
        refresh_btn = QPushButton('Yenile')
        refresh_btn.clicked.connect(self.refresh_startup)
        s_footer.addWidget(refresh_btn)
        s_layout.addLayout(s_footer)
        tabs.addTab(startup_tab, 'Başlangıç Öğeleri')

        # Tab 2: Safe HKCU Tweaks
        tweaks_tab = QWidget()
        t_layout = QVBoxLayout(tweaks_tab)
        t_info = QLabel(
            'Yalnızca geçerli kullanıcıya (HKCU) uygulanan, yönetici izni gerektirmeyen ve '
            'tek tıkla geri alınabilen güvenli kurulum sonrası Windows tercihleri.'
        )
        t_info.setWordWrap(True)
        t_layout.addWidget(t_info)

        for tweak in SAFE_TWEAKS:
            chk = QCheckBox(tweak['name'])
            chk.setToolTip(tweak['description'])
            chk.toggled.connect(lambda state, tid=tweak['id']: self._on_tweak_toggled(tid, state))
            t_layout.addWidget(chk)
            desc = QLabel('   ' + tweak['description'])
            desc.setWordWrap(True)
            t_layout.addWidget(desc)
            self._tweak_checks[tweak['id']] = chk
        t_layout.addStretch()

        t_footer = QHBoxLayout()
        revert_btn = QPushButton('Tümünü Varsayılana Döndür')
        revert_btn.clicked.connect(self.revert_all_tweaks)
        t_footer.addWidget(revert_btn)
        t_footer.addStretch()
        t_layout.addLayout(t_footer)
        tabs.addTab(tweaks_tab, 'Hızlı Windows Ayarları')

        # Dialog footer
        footer = QHBoxLayout()
        footer.addStretch()
        close_btn = QPushButton('Kapat')
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        layout.addLayout(footer)

        self.refresh_startup()
        self.refresh_tweaks()

    def refresh_startup(self):
        entries = list_startup_entries()
        self.startup_table.setRowCount(len(entries))
        for i, entry in enumerate(entries):
            self.startup_table.setItem(i, 0, QTableWidgetItem(entry['name']))
            self.startup_table.setItem(i, 1, QTableWidgetItem(entry['location']))
            self.startup_table.setItem(i, 2, QTableWidgetItem(entry['command']))
        self.startup_count.setText(f'{len(entries)} başlangıç öğesi')

    def refresh_tweaks(self):
        self._loading_tweaks = True
        for tweak in SAFE_TWEAKS:
            state = get_tweak_status(tweak['id'])
            chk = self._tweak_checks[tweak['id']]
            chk.setEnabled(state is not None)
            chk.setChecked(bool(state))
        self._loading_tweaks = False

    def _on_tweak_toggled(self, tweak_id: str, enabled: bool):
        if self._loading_tweaks:
            return
        try:
            set_tweak(tweak_id, enabled)
        except OSError as exc:
            QMessageBox.warning(self, 'Ayar uygulanamadı', str(exc))
            self.refresh_tweaks()

    def revert_all_tweaks(self):
        answer = QMessageBox.question(
            self,
            'Varsayılana döndür',
            'Tüm hızlı Windows ayarları varsayılan durumlarına döndürülsün mü?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        for tweak in SAFE_TWEAKS:
            try:
                set_tweak(tweak['id'], False)
            except OSError:
                continue
        self.refresh_tweaks()
