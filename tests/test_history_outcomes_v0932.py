"""0.9.32 history classification and localized operation progress."""
from rundows.utils.history import filter_events, event_outcome
from rundows.localization.i18n import translate
from pathlib import Path
import ast

SOURCE=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SOURCE)
def method(name):
    return ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_failure_cannot_be_mistaken_for_success():
    entries=[{"status":"Başarısız"},{"status":"Başarılı"},{"status":"Tamamlandı"},{"status":"Hata"},{"status":"Durduruldu"}]
    assert [e["status"] for e in filter_events(entries,state=1)]==["Başarılı","Tamamlandı"]
    assert [e["status"] for e in filter_events(entries,state=2)]==["Başarısız","Hata","Durduruldu"]

def test_unrecognized_history_status_is_not_misclassified():
    assert event_outcome("Bilinmiyor")=="other"
    assert event_outcome("failed")=="failure"

def test_history_displays_translated_type_but_exports_unmodified_data():
    assert "if j in (1, 2, 3)" in method("refresh_history")
    assert "export_events_csv(Path(dest), self.visible_history)" in method("export_history")
    assert translate("drivers","en")=="Drivers"

def test_operation_finish_logs_and_status_are_localized():
    install=method("install_finished")
    upgrade=method("upgrade_finished")
    assert "translate('SONUÇ: ', self.language)" in install
    assert "translate('SONUÇ: ', self.language)" in upgrade
    assert "operation_result(" in install and "operation_result(" in upgrade
    assert translate("Bazı paketler başarısız","en")=="Some packages failed"
