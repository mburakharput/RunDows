"""Compact dashboard preserves full operation tooling behind an obvious button."""
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")

def test_operation_details_collapsed_without_removing_features():
    assert "self.operation_expand_toggle=QPushButton('Ayrıntıları aç  ▾')" in SOURCE
    assert "self.operation_expand_toggle.setCheckable(True)" in SOURCE
    assert "self.operation_expanded_area.setVisible(False)" in SOURCE
    assert "self.operation_expand_toggle.toggled.connect(self.toggle_operation_details)" in SOURCE
    assert "expanded_layout.addWidget(self.operation_table)" in SOURCE
    assert "expanded_layout.addWidget(self.operation_status_filter)" in SOURCE
    assert "self.operation_table.setMaximumHeight(150)" in SOURCE
    assert "self.operation_detail_text.setMaximumHeight(130)" in SOURCE
    assert "self.operation_empty_label.setVisible(not ordered)" in SOURCE
    assert "table.setVisible(bool(ordered))" in SOURCE

def test_operation_features_still_wired():
    assert "self.operation_detail_toggle.toggled.connect(self.operation_detail_text.setVisible)" in SOURCE
    assert "self.operation_table.itemSelectionChanged.connect(self.remember_operation_selection)" in SOURCE
    assert "button('Kaydı kopyala',self.copy_operation_details)" in SOURCE
    assert "button('Kaydı dışa aktar',self.export_operation_details)" in SOURCE
    assert "opbox.addWidget(self.operation_summary)" in SOURCE

def test_dashboard_hero_is_compact():
    assert "tools.addWidget(button('↻  Sistem özetini yenile',self.refresh_dashboard))" in SOURCE
    assert "tools.addWidget(button('İşlem geçmişi  →',lambda:self.switch(8)))" in SOURCE
    assert "tools.addWidget(button('Sistem araçları  →',lambda:self.switch(6)))" in SOURCE
    assert "l.addWidget(panel(hero))" in SOURCE
    assert "def toggle_operation_details(self, checked):" in SOURCE
    assert "self.operation_expand_toggle.setText('Ayrıntıları gizle  ▴' if checked else 'Ayrıntıları aç  ▾')" in SOURCE

def test_quick_actions_replace_redundant_status_cards():
    page=SOURCE.split("    def build_page(self,i,l):",1)[1].split("    def dashboard_snapshot(self):",1)[0]
    assert page.index("l.addWidget(panel(hero))") < page.index("l.addWidget(label('Hızlı İşlemler',17,True))")
    assert page.index("l.addWidget(label('Hızlı İşlemler',17,True))") < page.index("l.addWidget(label('Sistem Bilgileri',17,True))")
    assert "metrics=QGridLayout()" not in page
    assert "operation_head.addWidget(self.operation_expand_toggle)" in page
    assert "opbox.addLayout(operation_head)" in page
    assert "if not hasattr(self,'dashboard_last_refresh'):return" in SOURCE

def test_no_operations_have_clear_summary():
    assert "summary='Henüz işlem yapılmadı.'" in SOURCE

def test_active_operation_is_visible_without_expanding_table():
    assert "if item.state in ('running','cancelling')" in SOURCE
    assert 'summary=f"{active.name} · {active.stage}{progress}  |  {summary}"' in SOURCE
    assert "self.operation_summary.setToolTip(summary)" in SOURCE

def test_home_has_only_one_operation_history_surface():
    page=SOURCE.split("    def build_page(self,i,l):",1)[1].split("    def dashboard_snapshot(self):",1)[0]
    assert "self.dashboard_recent=" not in page
    assert "l.addWidget(label('Son İşlemler',17,True))" not in page
    assert "operation_head.addWidget(self.operation_expand_toggle)" in page
    assert "button('İşlem geçmişi  →',lambda:self.switch(8))" in page

def test_only_home_quick_actions_use_compact_tile_style():
    page=SOURCE.split("    def build_page(self,i,l):",1)[1].split("    def dashboard_snapshot(self):",1)[0]
    quick=page.split("            self.grid(l,[self.tile('Program kur'",1)[1].split("],3)",1)[0]
    assert quick.count("compact=True") == 6
    assert "def tile(self,name,desc,action=None,number=None,primary=False,compact=False):" in SOURCE
    assert "if action and not compact:" in SOURCE
    assert "title_button=QPushButton(name)" in SOURCE
    assert "title_button.clicked.connect(" in SOURCE
    assert "card.setMaximumHeight(100)" in SOURCE
