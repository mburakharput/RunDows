"""Post-format recommendations remain optional, categorized winget packages."""
import ast
from pathlib import Path

SOURCE=(Path(__file__).resolve().parents[2]/'main.py').read_text(encoding='utf-8')
TREE=ast.parse(SOURCE)
catalog=next(n for n in TREE.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CATALOG' for t in n.targets))
items=ast.literal_eval(catalog.value)

def test_recommended_packages_have_unique_valid_winget_ids():
    from rundows.services import PKG
    ids=[item[2] for item in items]
    assert len(ids)==len(set(ids))
    assert all(len(item)==4 and PKG.fullmatch(item[2]) for item in items)

def test_post_install_categories_have_recommendations():
    categories={item[3] for item in items}
    for category in ('Verimlilik','Ofis','Güvenlik','İletişim','İnternet','Medya','Araçlar','Geliştirme'):
        assert category in categories

def test_useful_windows_tools_are_optional_choices():
    ids={item[2] for item in items}
    assert {'Microsoft.PowerToys','voidtools.Everything','ShareX.ShareX','SumatraPDF.SumatraPDF','TheDocumentFoundation.LibreOffice'}.issubset(ids)
    assert "if not (self.selected or getattr(self, 'extra_packages', set()))" in SOURCE
    assert 'QMessageBox.question' in SOURCE
