from pathlib import Path
import ast
import json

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
    root = Path(__file__).resolve().parents[1]
    tree = ast.parse(source)
    version = next(
        node.value.value
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == 'APP_VERSION' for target in node.targets)
        and isinstance(node.value, ast.Constant)
    )
    release_version = json.loads((root / 'release-config.json').read_text(encoding='utf-8'))['version']
    assert version == release_version
