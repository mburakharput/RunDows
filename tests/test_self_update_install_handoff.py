"""Verified self-update installer handoff closes the app only after launch."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
node=next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name=='on_self_update_result')
code=ast.get_source_segment(SOURCE,node)

def test_verified_installer_launched_before_app_exits():
    assert 'launch_verified_installer(installer' in code
    assert 'self.finish_self_update_shutdown()' in code
    assert code.index('launch_verified_installer(installer') < code.index('self.finish_self_update_shutdown()')
    assert 'QApplication.instance().quit()' not in code

def test_installer_launch_failure_keeps_app_open():
    assert "safe_failure_detail(exc)" in code
    assert "shutil.rmtree(installer.parent,ignore_errors=True)" in code
    assert "translate('Kurulum başlatılamadı: ',self.language)" in code
    assert 'return' in code.split('QApplication.instance().quit()')[0]
