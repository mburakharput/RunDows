"""Expanded read-only home dashboard details."""
import ast
from pathlib import Path

SRC=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SRC)
def body(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.get_source_segment(SRC,node)

def test_details_use_compact_icon_cards_instead_of_text_area():
    code=body('build_page')
    assert 'self.dashboard_detail_cards={}' in code
    assert 'detail_grid=QGridLayout()' in code
    assert 'card_icon(icon_name).pixmap(23,23)' in code
    assert 'self.dashboard_details=QTextEdit()' not in code

def test_details_refresh_from_system_report():
    code=body('refresh_dashboard')
    assert 'report=system_report()' in code
    assert 'self.dashboard_detail_cards.items()' in code
    assert 'widget.setText(detail_values.get(' in code
    layout=body('build_page')
    for title in ('Windows sürümü','İşlemci','Mimari','Bellek','Disk','Winget'):
        assert title in layout

def test_memory_readout_uses_windows_api_without_mutation():
    code=body('dashboard_memory_text')
    assert 'GlobalMemoryStatusEx' in code
    assert 'ullTotalPhys' in code
    assert 'ullAvailPhys' in code
