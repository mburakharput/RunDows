"""Regression tests for code quality, UTF-8 handling, and security hardening."""

import csv
import io
import tempfile
from pathlib import Path

import pytest

import main
from rundows import APP_VERSION
from rundows.core.constants import PKG, WINGET_FALLBACK_PAGES
from rundows.services.profiles import manager as profile_manager
from rundows.utils.history import _csv_cell, export_events_csv
from rundows.utils.logo import fetch_icon


def test_csv_formula_injection_neutralized(tmp_path):
    assert _csv_cell('=CMD|\' /C calc\'!A0') == "'=CMD|' /C calc'!A0"
    assert _csv_cell('+SUM(A1:A2)') == "'+SUM(A1:A2)"
    assert _csv_cell('-1+2') == "'-1+2"
    assert _csv_cell('@HYPERLINK("http://evil")') == "'@HYPERLINK(\"http://evil\")"
    assert _csv_cell('Normal metin') == 'Normal metin'
    assert _csv_cell(None) == ''

    out = tmp_path / 'events.csv'
    export_events_csv(out, [
        {'date': '2027-01-01', 'type': 'Test', 'detail': '=1+1', 'status': 'Tamamlandı'},
    ])
    rows = list(csv.reader(out.read_text(encoding='utf-8-sig').splitlines()))
    assert rows[1][2] == "'=1+1"


def test_fetch_icon_rejects_svg_event_handlers_and_foreignobject(tmp_path):
    for bad_svg in (
        b'<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)"></svg>',
        b'<svg xmlns="http://www.w3.org/2000/svg"><foreignObject></foreignObject></svg>',
        b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
    ):
        class FakeResponse(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *args): return False

        with pytest.raises(ValueError, match='Invalid SVG'):
            fetch_icon(tmp_path, 'bad-icon', '#123456', lambda req, timeout=8: FakeResponse(bad_svg))


def test_winget_table_rows_parser():
    sample = (
        'Name              Id                 Version   Available  Source\n'
        '-----------------------------------------------------------------\n'
        'Google Chrome     Google.Chrome      120.0.0   121.0.0    winget\n'
    )
    upgrades = main.parse_winget_upgrades(sample)
    assert len(upgrades) == 1
    assert upgrades[0]['id'] == 'Google.Chrome'
    assert upgrades[0]['available'] == '121.0.0'

    search = (
        'Name              Id                 Version\n'
        '--------------------------------------------\n'
        '7-Zip             7zip.7zip          24.08\n'
    )
    found = main.parse_winget_search(search)
    assert len(found) == 1
    assert found[0][2] == '7zip.7zip'


def test_constants_and_profile_pkg_stay_in_sync():
    assert profile_manager.PKG is PKG
    assert 'Microsoft.PowerToys' in WINGET_FALLBACK_PAGES
    assert main.APP_VERSION == APP_VERSION
    assert set(main.WINGET_FALLBACK_PAGES) == set(WINGET_FALLBACK_PAGES)


def test_worker_cancel_handles_missing_process():
    installer = main.InstallWorker(['7zip.7zip'])
    installer.process = None
    installer.cancel()
    assert installer.abort is True

    upgrader = main.UpgradeWorker(['7zip.7zip'])
    upgrader.process = None
    upgrader.cancel()
    assert upgrader.abort is True
