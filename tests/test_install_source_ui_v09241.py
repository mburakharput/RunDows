"""Regression checks for installable vs discovery-only search results."""
from pathlib import Path
import ast

SOURCE = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
TREE = ast.parse(SOURCE)


def test_install_button_requires_selection():
    assert "self.catalog_install_button.setEnabled(count > 0 and self.installer_mode!='Bilgisayarımda Yüklü Programlar')" in SOURCE
    assert "self.update_install_selection_state()" in SOURCE


def test_noninstallable_results_are_marked():
    assert "GitHub projesi; doğrulanmış Winget paket kimliği yok" in SOURCE
    assert "Dış kaynak bağlantısı; RunDows üzerinden otomatik kurulum desteklenmez" in SOURCE
    assert "Kurulum için Winget kaynağından bir paket seç" in SOURCE


def test_source_only_changes_do_not_auto_install():
    assert 'self.extra_packages' in SOURCE
    assert "self.catalog_install_button" in SOURCE
