from pathlib import Path

def test_no_redundant_header():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8")
    assert "RunDows  /  Windows Kurulum ve Bakım Merkezi" not in source
    assert "header.addStretch()" in source
    assert "Tema değiştir" in source
