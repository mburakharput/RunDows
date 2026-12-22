"""Failed Winget package reporting is informative and never auto-installs fallback links."""
import ast
from pathlib import Path
from rundows.localization.i18n import translate
SRC=(Path(__file__).resolve().parents[1]/"main.py").read_text(encoding="utf-8")
TREE=ast.parse(SRC)

def method(name):
    return ast.unparse(next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_failed_ids_reported_before_optional_official_links():
    code=method("show_failed_install_links")
    assert "self.last_failed_installs = list(failed_ids)" in code
    assert "self.install_log.append(" in code
    assert code.index("self.last_failed_installs =") < code.index("if not links:")
    assert "QDesktopServices.openUrl" in code
    assert "os.startfile" not in code

def test_install_history_keeps_failed_package_ids():
    assert "'failed_packages': getattr(self, 'last_failed_installs', [])" in method("install_finished")
    assert "self.last_failed_installs = []" in method("preview_install")

def test_failure_status_and_explanation_translated():
    assert "translate('Başarılı' if succeeded else 'Başarısız', self.language)" in method("show_install_package_result")
    assert translate("Kurulamayan paketler: ","en")=="Failed packages: "
    assert "will not start automatically" in translate(
        "Kurulamayan paketler için resmî indirme bağlantıları sunuldu. İndirme ve kurulum otomatik başlatılmaz.","en")
