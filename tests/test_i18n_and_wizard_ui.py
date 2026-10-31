"""Regression checks for translation preferences and setup wizard navigation."""
import ast
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SRC=(ROOT/'main.py').read_text(encoding='utf-8')
I18N=(ROOT/'i18n.py').read_text(encoding='utf-8')
TREE=ast.parse(SRC)

def method(name):
    return ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_language_selection_is_persisted_and_reversible():
    assert "self.prefs.setValue('language', language)" in method('set_language')
    assert "self.language_combo.addItem('English', 'en')" in SRC
    assert "self.language_combo.addItem('Türkçe', 'tr')" in SRC
    assert "setProperty('rundows_tr_text', original)" in method('apply_language')
    assert "translate(original, self.language)" in method('apply_language')
    ast.parse(I18N)

def test_wizard_is_real_navigable_persistent_checklist():
    body=method('wizard')
    assert "self.switch(n)" in body
    assert "self.save_wizard_state()" in body
    assert "self.update_wizard_progress()" in body
    assert "target.replace" not in method('save_wizard_state')
    assert "tmp.replace(target)" in method('save_wizard_state')

def test_brand_footer_is_clean():
    assert 'Winget entegrasyonu' not in method('_ui')
    assert 'Windows yönetim merkezi' in method('_ui')
    assert "label('mburakharput'" in method('_ui')

def test_wizard_activity_is_informational_not_automatic_completion():
    activity=method('refresh_wizard_activity')
    assert 'load_events()' in activity
    assert 'self.wizard_event_types[i]' in activity
    assert '.setChecked(' not in activity
    assert 'self.refresh_wizard_activity()' in method('switch')

def test_language_switch_updates_comboboxes_and_tables():
    body=method('apply_language')
    assert 'self.findChildren(QComboBox)' in body
    assert 'self.findChildren(QTableWidget)' in body
    assert 'combo.setItemText(' in body
    assert 'item.setText(translate(original, self.language))' in body
