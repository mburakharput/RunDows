from pathlib import Path

def test_theme_label_background_is_transparent():
    source=(Path(__file__).parents[1]/"main.py").read_text(encoding="utf-8")
    dark=source.split('DARK = """',1)[1].split('"""',1)[0]
    light=source.split('LIGHT = """',1)[1].split('"""',1)[0]
    assert "QLabel {background:transparent" in dark
    assert "QLabel {background:transparent" in light

def test_less_harsh_dark_background():
    source=(Path(__file__).parents[1]/"main.py").read_text(encoding="utf-8")
    dark=source.split('DARK = """',1)[1].split('"""',1)[0]
    assert "#13283B" in dark and "#1B3951" in dark
