"""Wizard saved indices follow the currently configured step count."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)

def test_saved_wizard_steps_use_actual_step_count():
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name=='load_wizard_state')
    body=ast.get_source_segment(SOURCE,node)
    assert "len(getattr(self,'wizard_steps',[]))" in body
    assert '0<=n<count' in body
    assert '0<=n<8' not in body
    assert 'type(n) is int' in body

def test_wizard_save_remains_atomic():
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name=='save_wizard_state')
    body=ast.get_source_segment(SOURCE,node)
    assert "target.with_suffix('.tmp')" in body
    assert 'tmp.replace(target)' in body
