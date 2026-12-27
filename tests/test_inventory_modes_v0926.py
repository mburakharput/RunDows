import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_installer_has_three_distinct_modes():
    code = (ROOT / 'main.py').read_text(encoding='utf-8')
    for name in ('Gerekli Programlar','Bilgisayarımda Yüklü Programlar','Arama Sonuçları'):
        assert name in code
    assert 'self.installer_mode=' in code
    assert 'def render_installed_inventory' in code

def test_inventory_collects_registry_and_store():
    code = (ROOT / 'rundows/services/inventory/registry.py').read_text(encoding='utf-8')
    for marker in ('HKEY_LOCAL_MACHINE','HKEY_CURRENT_USER','WOW6432Node','Get-AppxPackage','DisplayName','DisplayVersion'):
        assert marker in code
    ast.parse(code)

def test_inventory_is_read_only():
    code = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert "self.catalog_install_button.setEnabled(False)" in code
    assert 'FullInventoryWorker' in code
