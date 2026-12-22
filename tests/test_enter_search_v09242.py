from pathlib import Path
import ast

SOURCE = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
TREE = ast.parse(SOURCE)


def test_installer_enter_starts_real_search():
    assert "self.search.returnPressed.connect(lambda: self.search_winget() if self.installer_mode=='Arama Sonuçları' else self.refresh_catalog())" in SOURCE


def test_updates_enter_triggers_handler():
    assert 'self.upgrade_search.returnPressed.connect(self.search_updates_on_enter)' in SOURCE
    func = next(node for node in ast.walk(TREE) if isinstance(node, ast.FunctionDef) and node.name == 'search_updates_on_enter')
    body = ast.unparse(func)
    assert 'self.scan_updates()' in body
    assert 'self.render_upgrades()' in body
    assert "getattr(self, '_upgrade_scan_busy', False)" in body
    assert 'self.scan_worker.isRunning()' not in body


def test_scan_tracks_successful_results():
    func = next(node for node in ast.walk(TREE) if isinstance(node, ast.FunctionDef) and node.name == 'show_scan_results')
    body = ast.unparse(func)
    assert 'self.upgrades_scanned_once = True' in body
    assert 'if error:' in body
    assert body.index('if error:') < body.index('self.upgrades_scanned_once = True')
    assert 'return' in body.split('self.upgrades_scanned_once = True')[0]
