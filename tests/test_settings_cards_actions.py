"""Settings cards must lead to actual actions rather than remain static."""
from pathlib import Path
import ast

TREE = ast.parse((Path(__file__).resolve().parents[1] / "main.py").read_text(encoding="utf-8"))
settings = next(n for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef) and n.name == "settings")
body = ast.unparse(settings)

def test_settings_cards_have_actions():
    assert "self.language_combo" in body
    assert "self.set_language(self.language_combo.currentData())" in body
    assert "action=self.show_language_info" not in body
    assert "action=self.show_security_info" in body
    assert "action=self.open_data_dir" in body
    assert "action=lambda: self.switch(2)" in body

def test_security_information_does_not_offer_a_bypass():
    functions = {n.name: ast.unparse(n) for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef)}
    assert "QMessageBox.information" in functions["show_security_info"]
    assert "Ed25519" in functions["show_security_info"]
    assert "QMessageBox.information" in functions["show_language_info"]

def test_appearance_uses_explicit_light_dark_controls():
    assert "self.light_theme_button" in body
    assert "self.dark_theme_button" in body
    assert "self.refresh_theme_controls()" in body
    functions = {n.name: ast.unparse(n) for n in ast.walk(TREE) if isinstance(n, ast.FunctionDef)}
    assert "self.prefs.setValue('theme', self.theme)" in functions["set_theme"]
    assert "control.setEnabled(self.theme != theme)" in functions["refresh_theme_controls"]
