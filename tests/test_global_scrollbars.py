"""All scrollable widgets inherit theme-consistent scrollbar styling."""
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
DARK=SOURCE.split('DARK = """',1)[1].split('"""',1)[0]
LIGHT=SOURCE.split('LIGHT = """',1)[1].split('"""',1)[0]

def test_scrollbars_have_global_style_in_both_themes():
    for theme in (DARK,LIGHT):
        for selector in ("QScrollBar:vertical","QScrollBar:horizontal",
                         "QScrollBar::handle:vertical","QScrollBar::handle:horizontal"):
            assert selector in theme
        assert "border-radius:4px" in theme
        assert "QScrollBar::add-line:vertical" in theme
        assert "QScrollBar::sub-line:horizontal" in theme

def test_app_applies_shared_stylesheet():
    assert "setStyleSheet(DARK if self.theme=='dark' else LIGHT)" in SOURCE
