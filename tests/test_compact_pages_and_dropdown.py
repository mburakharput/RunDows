"""Compact page layout must retain working controls and keep wizard accessible."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)

def body(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(SOURCE,node)

def test_backup_page_uses_actions_without_inactive_tiles():
    code=body('files')
    assert 'self.grid(l,[' not in code
    for callback in ('self.backup_files','self.list_backup_files','self.preview_backup','self.restore_files'):
        assert callback in code

def test_wizard_rows_have_inner_padding():
    code=body('wizard')
    assert 'row.setContentsMargins(16,10,16,10)' in code
    assert 'check.setMinimumWidth(24)' in code
    assert 'self.save_wizard_state()' in code
    assert "self.switch(n)" in code

def test_shared_combo_popup_has_minimum_width():
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.ClassDef) and n.name=='QComboBox')
    code=ast.get_source_segment(SOURCE,node)
    assert 'view.setMinimumWidth(260)' in code
    assert 'self.setView(view)' in code
