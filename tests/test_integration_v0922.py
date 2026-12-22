"""Cross-module regression coverage without mutating Windows system state."""
import ast
import json
import tempfile
from pathlib import Path

import pytest
from rundows.services import safe_backup, inspect_backup, restore_backup, write_profile, read_profile
from rundows.utils.history import filter_events, export_events_csv

ROOT=Path(__file__).resolve().parents[1]


def test_profile_backup_restore_roundtrip():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        src=root/'source';src.mkdir()
        (src/'ayarl ar.txt').write_text('Türkçe karakter: ğ ü ş İ',encoding='utf-8')
        archive=root/'backup.zip'
        assert safe_backup(src,archive)==1
        result=inspect_backup(archive,root/'restored')
        assert result['count']==1
        assert restore_backup(archive,root/'restored')==1
        assert (root/'restored'/'ayarl ar.txt').read_text(encoding='utf-8')=='Türkçe karakter: ğ ü ş İ'
        # Never overwrite existing files on a repeat restoration.
        with pytest.raises(ValueError):
            restore_backup(archive,root/'restored')
        profile=root/'profile.json'
        write_profile(profile,{'name':'Deneme','packages':['7zip.7zip','Google.Chrome'], 'folders':[str(src)]})
        p=read_profile(profile)
        assert p['packages']==['7zip.7zip','Google.Chrome']
        assert p['folders']==[str(src)]


def test_history_csv_and_filter_flow():
    items=[{'date':'2026-10-29','type':'backup','status':'Başarılı','detail':'Klasör yedeklendi'},
           {'date':'2026-10-29','type':'winget','status':'Başarısız','detail':'Kurulum hatası'}]
    matches=filter_events(items,'yedeklendi',0)
    assert len(matches)==1 and matches[0]['type']=='backup'
    with tempfile.TemporaryDirectory() as tmp:
        target=Path(tmp)/'history.csv'
        export_events_csv(target,matches)
        text=target.read_text(encoding='utf-8-sig')
        assert 'Klasör yedeklendi' in text


def test_wizard_routes_are_real_sidebar_indices():
    tree=ast.parse((ROOT/'main.py').read_text(encoding='utf-8'))
    main=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Main')
    wizard=next(n for n in main.body if isinstance(n,ast.FunctionDef) and n.name=='wizard')
    assignments=[n for n in ast.walk(wizard) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Attribute) and t.attr=='wizard_steps' for t in n.targets)]
    assert len(assignments)==1
    steps=ast.literal_eval(assignments[0].value)
    assert len(steps)==8
    assert all(0<=index<10 for _,index,_ in steps)
    assert [index for _,index,_ in steps]==[6,3,1,2,4,5,6,8]


def test_microsoft_store_search_runs_in_windows_branch():
    tree=ast.parse((ROOT/'main.py').read_text(encoding='utf-8'))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='WingetSearchWorker')
    run=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='run')
    win_if=next(n for n in run.body if isinstance(n,ast.If) and isinstance(n.test,ast.Compare) and ast.unparse(n.test)=="sys.platform == 'win32'")
    assert 'msstore' in ast.unparse(win_if.body)
    assert 'msstore' not in ast.unparse(win_if.orelse)


def test_qt_navigation_and_theme_offscreen(monkeypatch):
    pytest.importorskip('PySide6')
    from PySide6.QtWidgets import QApplication
    from main import Main
    # UI-only test: background icon/network timers must not outlive the window.
    monkeypatch.setattr(Main, "auto_fetch_icons", lambda self: None)
    monkeypatch.setattr(Main, "queue_logos", lambda self, entries: None)
    monkeypatch.setattr(Main, "start_dynamic_logos", lambda self: None)
    app=QApplication.instance() or QApplication([])
    win=Main()
    try:
        assert len(win.nav)==10
        assert win.stack.count()==10
        for index in range(10):
            win.switch(index)
            assert win.stack.currentIndex()==index
        original=win.theme
        win.toggle_theme()
        assert win.theme!=original
        win.toggle_theme()
        assert win.theme==original
    finally:
        win.close()
