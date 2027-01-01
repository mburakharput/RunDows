"""Interactive Driver Health & Microsoft Update Catalog (WHQL) Audit Dialog."""
from __future__ import annotations

from urllib.parse import urlparse

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from rundows.services.drivers.catalog import search_catalog_for_devices
from rundows.services.drivers.devices import device_inventory, device_type_label
from rundows.services.drivers.health import summarize_driver_health
from rundows.services.drivers.oem import detect_installed_vendor_tools
from rundows.services.drivers.sources import catalog_search_url, official_source_for_device
from rundows.workers import TaskWorker

LEVEL_LABELS = {
    'critical': 'Sorunlu',
    'attention': 'Dikkat (genel/eksik)',
    'aged': 'Eski (3+ yıl)',
    'review': 'İncele (18+ ay)',
    'ok': 'Normal',
}

VERSION_STATUS_LABELS = {
    'newer': 'Daha yeni olabilir',
    'same': 'Aynı sürüm',
    'older': 'Daha eski',
    'unknown': 'Sürüm karşılaştırılamadı',
}

PRIORITY_CLASSES = frozenset({'display', 'net', 'media', 'sound', 'audioendpoint', 'bluetooth'})


class DriverAuditDialog(QDialog):
    """Read-only driver health audit and Microsoft Update Catalog WHQL scanner."""

    def __init__(self, parent=None, *, devices: list[dict] | None = None):
        super().__init__(parent)
        self.setWindowTitle('RunDows — Sürücü Sağlık & WHQL Katalog Taraması')
        self.resize(1020, 640)
        self.devices: list[dict] = list(devices or [])
        self.health_items: list[dict] = []
        self.catalog_rows: list[dict] = []
        self.vendor_tools: list[dict] = []
        self._worker: TaskWorker | None = None
        self._closing = False

        layout = QVBoxLayout(self)
        intro = QLabel(
            'Aygıtların sürücü sağlığını analiz eder, kurulu resmî üretici araçlarını (Dell/HP/Lenovo/Intel/AMD/NVIDIA) '
            'tespit eder ve Microsoft Update Catalog üzerinden WHQL imzalı sürücü adaylarını salt okunur tarar.'
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self.summary_label = QLabel('Durum: Tarama bekleniyor.')
        self.summary_label.setWordWrap(True)
        layout.addWidget(self.summary_label)

        self.vendor_label = QLabel('Tespit edilen üretici araçları: —')
        self.vendor_label.setWordWrap(True)
        layout.addWidget(self.vendor_label)

        # Controls row
        controls = QHBoxLayout()
        self.filter_combo = QComboBox()
        self.filter_combo.addItem('Tüm aygıtlar', 'all')
        self.filter_combo.addItem('Sorunlu / Dikkat / Eski', 'flagged')
        self.filter_combo.addItem('Ekran / Ağ / Ses / Bluetooth', 'priority')
        self.filter_combo.currentIndexChanged.connect(self.render_table)
        controls.addWidget(self.filter_combo)

        self.scan_health_btn = QPushButton('Donanım & Sağlık Tara')
        self.scan_health_btn.clicked.connect(self.scan_health)
        controls.addWidget(self.scan_health_btn)

        self.scan_catalog_btn = QPushButton("Microsoft Update Catalog'da Tara")
        self.scan_catalog_btn.clicked.connect(self.scan_catalog)
        controls.addWidget(self.scan_catalog_btn)

        controls.addStretch()
        layout.addLayout(controls)

        # Device / Health table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(['Aygıt', 'Tür', 'Sürüm', 'Tarih', 'Sağlık Durumu', 'Katalog / Not'])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.verticalHeader().hide()
        layout.addWidget(self.table, 1)

        # Footer buttons
        footer = QHBoxLayout()
        self.open_catalog_btn = QPushButton('Seçili Aygıtı Katalogda Aç ↗')
        self.open_catalog_btn.clicked.connect(self.open_selected_catalog)
        footer.addWidget(self.open_catalog_btn)

        self.open_vendor_btn = QPushButton('Üretici Destek Sayfası ↗')
        self.open_vendor_btn.clicked.connect(self.open_selected_vendor)
        footer.addWidget(self.open_vendor_btn)

        footer.addStretch()
        close_btn = QPushButton('Kapat')
        close_btn.clicked.connect(self.reject)
        footer.addWidget(close_btn)
        layout.addLayout(footer)

        self.refresh_vendor_tools()
        if self.devices:
            self._apply_health(self.devices)

    def refresh_vendor_tools(self):
        self.vendor_tools = detect_installed_vendor_tools()
        if self.vendor_tools:
            text = ', '.join(f"{t['vendor']} ({t['name']})" for t in self.vendor_tools)
            self.vendor_label.setText('Tespit edilen resmî üretici araçları: ' + text)
        else:
            self.vendor_label.setText('Tespit edilen resmî üretici araçları: Bulunamadı (Intel/AMD/NVIDIA/Dell/HP/Lenovo).')

    def _apply_health(self, devices: list[dict]):
        self.devices = list(devices)
        result = summarize_driver_health(self.devices)
        self.health_items = result['items']
        c = result['counts']
        self.summary_label.setText(
            f"Toplam: {c['total']} aygıt · Sorunlu: {c['critical']} · Dikkat: {c['attention']} · "
            f"Eski (3+ yıl): {c['aged']} · İncele (18+ ay): {c['review']} · Normal: {c['ok']}"
        )
        self.render_table()

    def _catalog_by_instance(self) -> dict[str, list[dict]]:
        grouped: dict[str, list[dict]] = {}
        for row in self.catalog_rows:
            key = str(row['device'].get('instance_id') or '').casefold()
            if key:
                grouped.setdefault(key, []).append(row['candidate'])
        return grouped

    def render_table(self):
        mode = self.filter_combo.currentData() or 'all'
        catalog_map = self._catalog_by_instance()
        rows = []
        for entry in self.health_items:
            dev = entry['device']
            health = entry['health']
            cls = str(dev.get('class_name') or '').strip().casefold()
            if mode == 'flagged' and health['level'] == 'ok':
                continue
            if mode == 'priority' and cls not in PRIORITY_CLASSES:
                continue
            rows.append(entry)

        self.table.setRowCount(len(rows))
        for i, entry in enumerate(rows):
            dev = entry['device']
            health = entry['health']
            key = str(dev.get('instance_id') or '').casefold()
            offers = catalog_map.get(key, [])
            if offers:
                top = offers[0]
                note = f"{len(offers)} WHQL aday · {top['version']} ({VERSION_STATUS_LABELS.get(top.get('version_status'), '—')})"
            else:
                note = '; '.join(health['reasons']) or '—'
            status_text = LEVEL_LABELS.get(health['level'], health['level'])
            values = [
                str(dev.get('name') or dev.get('instance_id') or ''),
                device_type_label(dev),
                str(dev.get('driver_version') or '—'),
                str(dev.get('driver_date') or '—'),
                status_text,
                note,
            ]
            for j, text in enumerate(values):
                item = QTableWidgetItem(text)
                if j == 0:
                    item.setData(Qt.ItemDataRole.UserRole, dev)
                self.table.setItem(i, j, item)

    def _selected_device(self) -> dict | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _set_busy(self, busy: bool):
        self.scan_health_btn.setEnabled(not busy)
        self.scan_catalog_btn.setEnabled(not busy)

    def scan_health(self):
        if self._worker is not None:
            return
        self._set_busy(True)
        self.summary_label.setText('Bağlı aygıtlar ve sürücü sağlığı taranıyor…')
        worker = TaskWorker(device_inventory)
        self._worker = worker

        def succeeded(devices):
            if not self._closing:
                self.refresh_vendor_tools()
                self._apply_health(devices or [])

        def failed(message):
            if not self._closing:
                self.summary_label.setText('Aygıt taraması başarısız: ' + str(message)[:160])

        def finished():
            self._worker = None
            worker.deleteLater()
            if not self._closing:
                self._set_busy(False)

        worker.succeeded.connect(succeeded)
        worker.failed.connect(failed)
        worker.finished.connect(finished)
        worker.start()

    def scan_catalog(self):
        if self._worker is not None:
            return
        if not self.devices:
            self.scan_health()
            return
        self._set_busy(True)
        self.summary_label.setText("Microsoft Update Catalog'da öncelikli sürücüler taranıyor…")
        worker = TaskWorker(search_catalog_for_devices, list(self.devices))
        self._worker = worker

        def succeeded(result):
            if self._closing:
                return
            self.catalog_rows = list((result or {}).get('rows') or [])
            scanned = (result or {}).get('scanned', 0)
            found = (result or {}).get('found', 0)
            newer = (result or {}).get('newer', 0)
            errs = len((result or {}).get('errors') or [])
            self.summary_label.setText(
                f'Katalog taraması tamamlandı: {scanned} aygıt tarandı · {found} WHQL aday · '
                f'{newer} daha yeni sürüm adayı' + (f' · {errs} sorgu hatası' if errs else '')
            )
            self.render_table()

        def failed(message):
            if not self._closing:
                self.summary_label.setText('Katalog taraması başarısız: ' + str(message)[:160])

        def finished():
            self._worker = None
            worker.deleteLater()
            if not self._closing:
                self._set_busy(False)

        worker.succeeded.connect(succeeded)
        worker.failed.connect(failed)
        worker.finished.connect(finished)
        worker.start()

    def open_selected_catalog(self):
        dev = self._selected_device()
        if not dev:
            QMessageBox.information(self, 'RunDows', 'Önce listeden bir aygıt seçin.')
            return
        catalog_map = self._catalog_by_instance()
        offers = catalog_map.get(str(dev.get('instance_id') or '').casefold(), [])
        url = (offers[0].get('detail_url') if offers else None) or catalog_search_url(dev)
        if not url:
            QMessageBox.information(self, 'RunDows', 'Bu aygıt için uygun donanım kimliği bulunamadı.')
            return
        parsed = urlparse(url)
        if parsed.scheme != 'https' or parsed.hostname != 'www.catalog.update.microsoft.com':
            return
        QDesktopServices.openUrl(QUrl(url))

    def open_selected_vendor(self):
        dev = self._selected_device()
        if not dev:
            QMessageBox.information(self, 'RunDows', 'Önce listeden bir aygıt seçin.')
            return
        info = official_source_for_device(dev)
        url = info.get('url')
        if not url:
            QMessageBox.information(self, 'RunDows', 'Bu aygıt için otomatik üretici bağlantısı belirlenemedi.')
            return
        QDesktopServices.openUrl(QUrl(url))

    def _stop_workers(self):
        self._closing = True
        if self._worker is not None:
            self._worker.wait(2000)

    def closeEvent(self, event):
        self._stop_workers()
        super().closeEvent(event)

    def done(self, result: int):
        self._stop_workers()
        super().done(result)
