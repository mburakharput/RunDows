"""Home control center keeps real navigation and readable refresh feedback."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)

def body(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(SOURCE,node)

def test_home_shortcuts_navigate_to_existing_sections():
    code=body('build_page')
    assert "button('İşlem geçmişi  →',lambda:self.switch(8))" in code
    assert "button('Sistem araçları  →',lambda:self.switch(6))" in code
    assert "button('↻  Sistem özetini yenile',self.refresh_dashboard)" in code

def test_refresh_updates_status_only_after_snapshot():
    code=body('refresh_dashboard')
    assert 'values,events=self.dashboard_snapshot()' in code
    assert "self.dashboard_last_refresh.setText(translate('Son kontrol: ',self.language)" in code
    assert code.index('values,events=self.dashboard_snapshot()') < code.index('self.dashboard_last_refresh.setText(')
