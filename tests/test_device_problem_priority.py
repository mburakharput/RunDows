"""Driver center should bring problematic devices to the top and show their status."""
import ast
from pathlib import Path

CODE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(CODE)

def test_problem_devices_sorted_first():
    method=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name=='render_devices')
    body=ast.unparse(method)
    assert "not bool(d.get('problem'))" in body
    assert "str(d.get('name', '')).casefold()" in body

def test_problem_device_has_explanatory_status():
    method=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name=='render_devices')
    body=ast.unparse(method)
    assert "cell.setToolTip" in body
    assert "Sorunlu" in body
    assert "Sorunlu aygıtlar listenin başında" in body
