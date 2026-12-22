"""Runtime driver feedback must follow selected language and bound errors."""
import ast
from pathlib import Path
from rundows.localization.i18n import translate

SRC=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SRC)

def method(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.unparse(node)

def test_driver_progress_uses_selected_language():
    code=method("run_driver_inline")
    assert "translate(heading, self.language)" in code
    assert "translate(' devam ediyor…', self.language)" in code
    assert "translate(' tamamlandı.', self.language)" in code
    assert "safe_failure_detail(message, 240)" in code

def test_driver_inventory_summary_localized():
    code=method("inspect_drivers")
    assert "translate('PnPUtil çıktı verdi fakat paket tablosu ayrıştırılamadı; ham çıktıyı inceleyebilirsin.', self.language)" in code
    assert translate("Sürücü paketleri taraması","en")=="Driver package scan"
    assert translate("Bir sürücü işlemi hâlâ devam ediyor.","en")=="A driver operation is still running."

def test_device_failure_bounded_and_localized():
    code=method("scan_devices")
    assert "safe_failure_detail(message, 250)" in code
    assert translate("Aygıt taraması başarısız: ","en")=="Device scan failed: "
