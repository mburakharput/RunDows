"""Fallback download links appear only for actual failed Winget installs."""
import ast
from pathlib import Path
from urllib.parse import urlparse

SOURCE=(Path(__file__).resolve().parents[1]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
def method(name):
    return ast.get_source_segment(SOURCE,next(n for n in ast.walk(TREE) if isinstance(n,ast.FunctionDef) and n.name==name))

def test_all_winget_catalog_entries_have_official_fallback():
    catalog=ast.literal_eval(next(n.value for n in TREE.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CATALOG' for t in n.targets)))
    pages=ast.literal_eval(next(n.value for n in TREE.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='WINGET_FALLBACK_PAGES' for t in n.targets)))
    assert set(item[2] for item in catalog)<=pages.keys()
    assert all(urlparse(url).scheme=='https' for url in pages.values())

def test_install_worker_reports_failed_ids_before_summary():
    cls=next(n for n in TREE.body if isinstance(n,ast.ClassDef) and n.name=='InstallWorker')
    text=ast.get_source_segment(SOURCE,cls)
    assert 'failed_packages=Signal(list)' in text
    assert 'failed_ids.append(pid)' in text
    assert text.index('self.failed_packages.emit(failed_ids)')<text.index('self.completed.emit(ok,failed)')

def test_fallback_buttons_created_only_for_failed_ids():
    handler=method('show_failed_install_links')
    assert 'for pid in failed_ids if pid in WINGET_FALLBACK_PAGES' in handler
    assert 'QDesktopServices.openUrl(QUrl(link))' in handler
    assert 'self.install_fallback_box.show()' in handler
    assert 'self.installer_worker.failed_packages.connect(self.show_failed_install_links)' in method('preview_install')
