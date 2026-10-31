"""Home navigation remains available after removing redundant status cards."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
def body(name):
    return ast.get_source_segment(SOURCE,next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_quick_actions_keep_real_page_destinations():
    code=body('build_page')
    for name in ('Program kur','Güncellemeleri kontrol et','Sürücüleri kontrol et','Kurulum asistanı'):
        assert "self.tile('"+name+"'" in code
    for dest in ('(1,)', '(2,)', '(5,)', '(7,)'):
        assert dest in code
    assert "button('İşlem geçmişi  →',lambda:self.switch(8))" in code

def test_removed_status_cards_do_not_occupy_dashboard():
    code=body('build_page')
    assert 'metrics=QGridLayout()' not in code
    assert "inner.addWidget(shortcut)" not in code
    assert "l.addWidget(label('Sistem Bilgileri',17,True))" in code
