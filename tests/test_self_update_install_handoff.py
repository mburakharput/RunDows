"""Verified self-update installer handoff closes the app only after launch."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name=='on_self_update_result')
code=ast.get_source_segment(SOURCE,node)

def test_verified_installer_launched_before_app_exits():
    assert 'verify_installer(' in code
    assert 'os.startfile(str(installer))' in code
    assert 'QApplication.instance().quit()' in code
    assert code.index('verify_installer(')<code.index('os.startfile(str(installer))')<code.index('QApplication.instance().quit()')

def test_installer_launch_failure_keeps_app_open():
    assert "safe_failure_detail(exc)" in code
    assert "shutil.rmtree(installer.parent,ignore_errors=True)" in code
    assert "translate('Kurulum başlatılamadı: ',self.language)" in code
    assert 'return' in code.split('QApplication.instance().quit()')[0]
