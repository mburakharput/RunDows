"""Dashboard status cards provide useful navigation to real application pages."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
def body(name):
    return ast.get_source_segment(SOURCE,next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_status_cards_have_existing_page_destinations():
    code=body('build_page')
    for mapping in ("'installed':1","'updates':2","'drivers':5","'activity':8"):
        assert mapping in code
    assert "lambda _checked=False,index=destination:self.switch(index)" in code

def test_shortcut_is_inside_its_status_card():
    code=body('build_page')
    assert "inner.addWidget(shortcut)" in code
    assert code.index('inner.addWidget(shortcut)') < code.index('metrics.addWidget(panel(inner)')
