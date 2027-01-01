"""Tests for the general developer & build toolchain catalog and UI wiring."""
from pathlib import Path

from rundows.core.constants import PKG
from rundows.services.packages.toolchains import (
    TECHNOLOGY_FAMILIES,
    detect_all_statuses,
    detect_item_status,
    filter_families,
    iter_items,
    selected_winget_ids,
    subtech_coverage_summary,
)

ROOT = Path(__file__).resolve().parents[1]


def test_all_technology_families_present_and_valid_winget_ids():
    family_ids = {f['id'] for f in TECHNOLOGY_FAMILIES}
    expected = {'common', 'python', 'javascript', 'dotnet', 'rust', 'cpp', 'java', 'go', 'flutter', 'extras'}
    assert expected <= family_ids
    for item in iter_items():
        wid = item.get('winget_id')
        if wid is not None:
            assert PKG.fullmatch(wid), f'Invalid Winget ID: {wid}'
    summary = subtech_coverage_summary()
    assert summary['families'] == len(TECHNOLOGY_FAMILIES)
    assert summary['winget_packages'] >= 25
    assert summary['manual_notes'] >= 5


def test_filter_families_by_family_and_subtech_query():
    rust_only = filter_families(family_id='rust')
    assert len(rust_only) == 1
    assert rust_only[0]['id'] == 'rust'

    tauri_matches = filter_families(query='tauri')
    names = [item['name'] for fam in tauri_matches for item in fam['items']]
    assert any('Rustup' in name or 'WebView2' in name or 'Tauri' in name for name in names)

    assert filter_families(query='olmayan-teknoloji-xyz') == []


def test_detect_item_status_uses_which_callback():
    fake_which = lambda cmd: 'C:\\Tools\\' + cmd + '.exe' if cmd == 'python' else None
    statuses = detect_all_statuses(which=fake_which)
    assert statuses['py-312'] == 'installed'
    assert statuses['go-sdk'] == 'missing'
    assert statuses['py-subtech-gui'] == 'manual'
    assert detect_item_status({'id': 'x', 'winget_id': 'Microsoft.EdgeWebView2Runtime', 'check_cmd': ()}, which=fake_which) == 'unknown'


def test_selected_winget_ids_dedupes_and_skips_manual():
    ids = selected_winget_ids(['common-vsbuildtools', 'cpp-vsbuildtools', 'flutter-vsbuildtools', 'py-subtech-gui'])
    assert ids == ['Microsoft.VisualStudio.2022.BuildTools']


def test_main_wires_toolchain_dialog_button_without_packpilot_label():
    source = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'Geliştirici Araçları' in source
    assert 'def open_toolchain_tools(self):' in source
    assert 'ToolchainDialog' in source
    assert 'PackPilot Araçları' not in source
    assert 'PackPilotDialog' not in source
