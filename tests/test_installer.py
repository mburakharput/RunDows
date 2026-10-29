import ast
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'main.py').read_text(encoding='utf-8')
tree=ast.parse(src)
def test_installer_safety_and_catalog():
    assert 'class InstallWorker(QThread)' in src
    assert 'class IconFetcher(QThread)' in src
    assert "QMessageBox.StandardButton.Yes" in src
    assert "'--id',pid,'--exact'" in src
    assert '--accept-source-agreements' in src
    assert '--accept-package-agreements' in src
    assert 'install-history.jsonl' in src
    assert 'simple-icons/simple-icons' in src
    assert 'setRowHeight(i,47)' in src
    assert 'self.catalog.setColumnCount(6)' in src
    assert 'self.installer_worker.cancel()' in src

