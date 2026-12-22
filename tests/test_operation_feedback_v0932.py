"""Regression checks for localized operation outcomes and update failure messages."""
import ast
from pathlib import Path
from rundows.operations.feedback import operation_result, safe_failure_detail
from rundows.localization.i18n import translate

ROOT=Path(__file__).resolve().parents[1]
MAIN=(ROOT/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(MAIN)

def method(name):
    node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name)
    return ast.unparse(node)

def test_operation_result_both_languages_and_failures():
    assert operation_result(2,0,False,"en")=="Completed: 2 successful, 0 failed"
    assert operation_result(1,2,False,"en").startswith("Completed with errors")
    assert operation_result(1,0,True,"tr").startswith("Durduruldu:")
    assert operation_result(1,2,False,"tr").startswith("Hatalarla tamamlandı:")

def test_failure_detail_is_bounded_and_single_line():
    assert safe_failure_detail(" error\nsecret\tdata ")=="error secret data"
    assert len(safe_failure_detail("x"*1000))==300
    assert safe_failure_detail(None)=="Unknown error"

def test_installer_and_upgrade_use_shared_formatter():
    assert "operation_result(success, failure, aborted, self.language)" in method("install_finished")
    assert "operation_result(ok, failed, aborted, self.language)" in method("upgrade_finished")

def test_self_update_errors_are_localized_and_bounded():
    assert "safe_failure_detail(error)" in method("on_self_update_found")
    assert "safe_failure_detail(error)" in method("on_self_update_result")
    assert "safe_failure_detail(exc)" in method("on_self_update_result")
    assert translate("Güncelleme engellendi","en")=="Update blocked"
    assert translate("Kurulum engellendi: ","en")=="Installation blocked: "
