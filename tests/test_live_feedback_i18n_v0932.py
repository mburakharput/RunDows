"""Live messages remain localized after workers update the UI."""
import ast
from pathlib import Path
from rundows.localization.i18n import translate

SRC=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SRC)
def body(name):
    return ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_device_scan_and_tooltip_localization():
    assert "translate('Donanım taraması devam ediyor…', self.language)" in body("scan_devices")
    assert "translate('Windows aygıtları arka planda yeniden taranıyor…', self.language)" in body("scan_devices")
    assert "translate('Windows bu aygıt için bir sorun bildirdi. Ayrıntıları görmek için satırı seçin.', self.language)" in body("render_devices")
    assert translate("Donanım taraması devam ediyor…","en").startswith("Hardware scan")

def test_upgrade_progress_localized_without_modifying_stage_data():
    progress=body("on_upgrade_progress")
    output=body("on_upgrade_output")
    assert "translate('Aranıyor · aşama tahmini', self.language)" in progress
    assert "translate(name, self.language)" in output
    assert "translate(' · aşama tahmini', self.language)" in output
    assert translate(" · aşama tahmini","en")==" · estimated stage"

def test_cancel_messages_follow_selected_language():
    for name in ("cancel_install","cancel_upgrade"):
        assert "translate('Durdurma isteği gönderildi…', self.language)" in body(name)
    assert translate("Durdurma isteği gönderildi…","en")=="Stop request sent…"
