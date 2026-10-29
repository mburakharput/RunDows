def test_structure():
    import ast
    from pathlib import Path
    ROOT=Path(__file__).resolve().parents[1]
    source=(ROOT/'main.py').read_text(encoding='utf-8')
    module=ast.parse(source)
    assert len([n for n in module.body if isinstance(n,ast.ClassDef) and n.name=='Main'])==1
    for s in ('Ana Sayfa','Program Kurucu','Güncelleme Merkezi','Kurulum Profilleri','Dosya ve Ayarlar','Sürücü Merkezi','Sistem Araçları','Kurulum Asistanı','İşlem Geçmişi','Ayarlar'):
        assert s in source
    assert (ROOT/'assets/rundows.svg').exists()
    print('Structure OK')
