"""Interactive dialog for selecting developer & build toolchain prerequisites."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
)

from rundows.services.packages.toolchains import (
    TECHNOLOGY_FAMILIES,
    detect_all_statuses,
    filter_families,
    selected_winget_ids,
    subtech_coverage_summary,
)
from rundows.services.profiles import write_profile
from rundows.workers import TaskWorker

STATUS_LABELS = {
    'installed': 'Kurulu (PATH)',
    'missing': 'Eksik',
    'unknown': 'Winget ile denetle',
    'manual': 'Ek adım (pip/npm/cargo)',
}


class ToolchainDialog(QDialog):
    """Browse technology families & sub-technologies and queue Winget installs."""

    def __init__(self, parent=None, *, on_add_packages=None):
        super().__init__(parent)
        self.setWindowTitle('RunDows — Geliştirici ve Derleme Araçları')
        self.resize(960, 620)
        self.on_add_packages = on_add_packages
        self.selected_item_ids: set[str] = set()
        self.statuses: dict[str, str] = {}
        self._scan_worker: TaskWorker | None = None
        self._updating_tree = False

        layout = QVBoxLayout(self)
        stats = subtech_coverage_summary()
        header = QLabel(
            f"{stats['families']} teknoloji ailesi ve {stats['winget_packages']} farklı Winget paketi. "
            'Her teknoloji ailesini veya alt teknolojiyi isteğe bağlı olarak seçip '
            'RunDows kurulum kuyruğuna ekleyebilirsiniz.'
        )
        header.setWordWrap(True)
        layout.addWidget(header)

        # Filter row
        filter_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText('Teknoloji, alt teknoloji veya Winget ID ara…')
        self.search_input.textChanged.connect(self.rebuild_tree)
        filter_row.addWidget(self.search_input, 1)

        self.family_combo = QComboBox()
        self.family_combo.addItem('Tüm teknoloji aileleri', 'all')
        for family in TECHNOLOGY_FAMILIES:
            self.family_combo.addItem(family['name'], family['id'])
        self.family_combo.currentIndexChanged.connect(self.rebuild_tree)
        filter_row.addWidget(self.family_combo)

        self.scan_btn = QPushButton('Durumu Kontrol Et')
        self.scan_btn.clicked.connect(self.scan_statuses)
        filter_row.addWidget(self.scan_btn)
        layout.addLayout(filter_row)

        # Quick selection row
        quick_row = QHBoxLayout()
        btn_all = QPushButton('Görünenleri Seç')
        btn_all.clicked.connect(lambda: self.select_visible(only_missing=False))
        btn_missing = QPushButton('Sadece Eksikleri Seç')
        btn_missing.clicked.connect(lambda: self.select_visible(only_missing=True))
        btn_clear = QPushButton('Seçimi Temizle')
        btn_clear.clicked.connect(self.clear_selection)
        quick_row.addWidget(btn_all)
        quick_row.addWidget(btn_missing)
        quick_row.addWidget(btn_clear)
        quick_row.addStretch()
        self.status_summary = QLabel('Durum kontrolü henüz çalıştırılmadı.')
        quick_row.addWidget(self.status_summary)
        layout.addLayout(quick_row)

        # 3-state checkbox tree
        self.tree = QTreeWidget()
        self.tree.setColumnCount(5)
        self.tree.setHeaderLabels(['Teknoloji / Araç', 'Alt Teknoloji Kapsamı', 'Winget ID', 'Tür', 'Durum'])
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tree.header().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.header().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.tree.setAlternatingRowColors(True)
        self.tree.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.tree, 1)

        # Action footer
        footer = QHBoxLayout()
        self.selection_label = QLabel('0 Winget paketi seçildi')
        footer.addWidget(self.selection_label)
        footer.addStretch()

        self.save_profile_btn = QPushButton('Profil Olarak Kaydet')
        self.save_profile_btn.clicked.connect(self.save_as_profile)
        footer.addWidget(self.save_profile_btn)

        self.add_btn = QPushButton('Seçilenleri Kurulum Kuyruğuna Ekle')
        self.add_btn.clicked.connect(lambda: self._apply_selection(start_now=False))
        footer.addWidget(self.add_btn)

        self.install_btn = QPushButton('Seçilenleri Şimdi Kur →')
        self.install_btn.clicked.connect(lambda: self._apply_selection(start_now=True))
        footer.addWidget(self.install_btn)

        close_btn = QPushButton('Kapat')
        close_btn.clicked.connect(self.reject)
        footer.addWidget(close_btn)
        layout.addLayout(footer)

        self.rebuild_tree()

    def rebuild_tree(self):
        self._updating_tree = True
        self.tree.clear()
        query = self.search_input.text()
        family_id = self.family_combo.currentData() or 'all'
        for family in filter_families(query, family_id):
            parent = QTreeWidgetItem(self.tree, [family['name'], family['description'], '', '', ''])
            parent.setFlags(parent.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsAutoTristate)
            parent.setData(0, Qt.ItemDataRole.UserRole, ('family', family['id']))
            parent.setExpanded(True)
            has_checked = False
            all_checked = True
            for item in family['items']:
                wid = item.get('winget_id') or ''
                kind = 'Zorunlu' if item.get('required') else 'İsteğe bağlı'
                status_key = self.statuses.get(item['id'])
                if status_key is None:
                    status_text = 'Ek adım (pip/npm/cargo)' if not wid else 'Kontrol edilmedi'
                else:
                    status_text = STATUS_LABELS.get(status_key, status_key)
                child = QTreeWidgetItem(
                    parent,
                    [item['name'], item['subtech'], wid or '—', kind, status_text],
                )
                child.setToolTip(0, item.get('note', ''))
                child.setToolTip(1, item.get('note', ''))
                child.setData(0, Qt.ItemDataRole.UserRole, ('item', item['id'], bool(wid)))
                if wid:
                    child.setFlags(child.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    checked = item['id'] in self.selected_item_ids
                    child.setCheckState(0, Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
                    has_checked = has_checked or checked
                    all_checked = all_checked and checked
                else:
                    child.setFlags(child.flags() & ~Qt.ItemFlag.ItemIsUserCheckable)
            if has_checked and all_checked:
                parent.setCheckState(0, Qt.CheckState.Checked)
            elif has_checked:
                parent.setCheckState(0, Qt.CheckState.PartiallyChecked)
            else:
                parent.setCheckState(0, Qt.CheckState.Unchecked)
        self._updating_tree = False
        self._update_selection_label()

    def _on_item_changed(self, item: QTreeWidgetItem, column: int):
        if self._updating_tree or column != 0:
            return
        meta = item.data(0, Qt.ItemDataRole.UserRole)
        if not meta:
            return
        if meta[0] == 'item' and meta[2]:
            if item.checkState(0) == Qt.CheckState.Checked:
                self.selected_item_ids.add(meta[1])
            else:
                self.selected_item_ids.discard(meta[1])
            self._update_selection_label()
        elif meta[0] == 'family':
            state = item.checkState(0)
            if state == Qt.CheckState.PartiallyChecked:
                return
            self._updating_tree = True
            for index in range(item.childCount()):
                child = item.child(index)
                cmeta = child.data(0, Qt.ItemDataRole.UserRole)
                if cmeta and cmeta[0] == 'item' and cmeta[2]:
                    child.setCheckState(0, state)
                    if state == Qt.CheckState.Checked:
                        self.selected_item_ids.add(cmeta[1])
                    else:
                        self.selected_item_ids.discard(cmeta[1])
            self._updating_tree = False
            self._update_selection_label()

    def _update_selection_label(self):
        ids = selected_winget_ids(self.selected_item_ids)
        self.selection_label.setText(f'{len(ids)} Winget paketi seçildi')

    def select_visible(self, *, only_missing: bool = False):
        if only_missing and not self.statuses:
            self.scan_statuses(select_missing_after=True)
            return
        self._updating_tree = True
        for i in range(self.tree.topLevelItemCount()):
            parent = self.tree.topLevelItem(i)
            for j in range(parent.childCount()):
                child = parent.child(j)
                meta = child.data(0, Qt.ItemDataRole.UserRole)
                if not meta or meta[0] != 'item' or not meta[2]:
                    continue
                item_id = meta[1]
                if not only_missing or self.statuses.get(item_id) == 'missing':
                    child.setCheckState(0, Qt.CheckState.Checked)
                    self.selected_item_ids.add(item_id)
        self._updating_tree = False
        self.rebuild_tree()

    def clear_selection(self):
        self.selected_item_ids.clear()
        self.rebuild_tree()

    def scan_statuses(self, *, select_missing_after: bool = False):
        if self._scan_worker is not None:
            return
        self.scan_btn.setEnabled(False)
        self.status_summary.setText('PATH üzerinde kurulu araçlar taranıyor…')
        worker = TaskWorker(detect_all_statuses)
        self._scan_worker = worker

        def succeeded(result):
            self.statuses = dict(result or {})
            installed = sum(1 for v in self.statuses.values() if v == 'installed')
            missing = sum(1 for v in self.statuses.values() if v == 'missing')
            self.status_summary.setText(f'Tarama tamamlandı: {installed} kurulu · {missing} eksik')
            if select_missing_after:
                self.select_visible(only_missing=True)
            else:
                self.rebuild_tree()

        def failed(message):
            self.status_summary.setText('Tarama başarısız: ' + str(message)[:120])

        def finished():
            self.scan_btn.setEnabled(True)
            self._scan_worker = None
            worker.deleteLater()

        worker.succeeded.connect(succeeded)
        worker.failed.connect(failed)
        worker.finished.connect(finished)
        worker.start()

    def save_as_profile(self):
        ids = selected_winget_ids(self.selected_item_ids)
        if not ids:
            QMessageBox.information(self, 'RunDows', 'Profil kaydetmek için en az bir Winget paketi seçin.')
            return
        dest, _ = QFileDialog.getSaveFileName(
            self,
            'Geliştirici Araçları Profilini Kaydet',
            'gelistirme-araclari-profili.json',
            'RunDows Profili (*.json)',
        )
        if not dest:
            return
        try:
            write_profile(Path(dest), {'name': 'Geliştirici ve Derleme Araçları', 'packages': ids, 'folders': []})
            QMessageBox.information(self, 'RunDows', f'Profil kaydedildi ({len(ids)} paket):\n{dest}')
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, 'Profil kaydedilemedi', str(exc))

    def _apply_selection(self, *, start_now: bool):
        ids = selected_winget_ids(self.selected_item_ids)
        if not ids:
            QMessageBox.information(self, 'RunDows', 'Kurulum için en az bir Winget paketi seçin.')
            return
        if self.on_add_packages:
            self.on_add_packages(ids, start_now=start_now)
        self.accept()
