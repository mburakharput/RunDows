from pathlib import Path

def test_wizard_module_wiring():
    source=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
    assert "('Kurulum profili', 3" in source
    assert "('Program kurulumu', 1" in source
    assert "('Güncellemeler', 2" in source
    assert "('Dosya ve ayarlar', 4" in source
    assert "('Sürücü kontrolü', 5" in source
    assert "('Sonuç ve işlem geçmişi', 8" in source
    assert 'go_to_next_wizard_step' in source
    assert 'reset_wizard_state' in source
    assert 'blockSignals(True)' in source

def test_version_updated():
    source=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
    assert 'APP_VERSION = "0.9.27.4"' in source
