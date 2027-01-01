"""Tests for the general developer & build toolchain catalog and install plan."""
from pathlib import Path

from rundows.core.constants import PKG
from rundows.services.packages.toolchains import (
    ALLOWED_MANAGERS,
    TECHNOLOGY_FAMILIES,
    build_toolchain_install_plan,
    detect_all_statuses,
    detect_item_status,
    filter_families,
    is_installable,
    iter_items,
    selected_winget_ids,
    subtech_coverage_summary,
)
from rundows.workers import ToolchainInstallWorker

ROOT = Path(__file__).resolve().parents[1]


def test_all_technology_families_present_and_all_items_installable():
    family_ids = {f['id'] for f in TECHNOLOGY_FAMILIES}
    expected = {'common', 'python', 'javascript', 'dotnet', 'rust', 'cpp', 'java', 'go', 'flutter', 'extras'}
    assert expected <= family_ids
    for item in iter_items():
        assert is_installable(item), f'Item is not installable: {item["id"]}'
        wid = item.get('winget_id')
        if wid is not None:
            assert PKG.fullmatch(wid), f'Invalid Winget ID: {wid}'
        spec = item.get('install_spec')
        if spec is not None:
            assert spec['manager'] in ALLOWED_MANAGERS
            assert spec['argv'][0] == spec['manager']
            assert all(not any(ch in arg for ch in '\r\n\x00') for arg in spec['argv'])
    summary = subtech_coverage_summary()
    assert summary['families'] == len(TECHNOLOGY_FAMILIES)
    assert summary['winget_packages'] >= 25
    assert summary['sdk_managed'] >= 15


def test_install_plan_orders_winget_first_and_includes_vs_override():
    plan = build_toolchain_install_plan([
        'py-pyinstaller',
        'py-312',
        'common-vsbuildtools',
        'cpp-vsbuildtools',
        'rust-tauri-cli',
        'go-wails-cli',
        'dotnet-maui',
    ])
    assert plan['winget_ids'] == ['Microsoft.VisualStudio.2022.BuildTools', 'Python.Python.3.12']
    assert 'VCTools' in plan['winget_overrides']['Microsoft.VisualStudio.2022.BuildTools']
    cmd_ids = [c['id'] for c in plan['commands']]
    assert cmd_ids == ['py-pyinstaller', 'dotnet-maui', 'rust-tauri-cli', 'go-wails-cli']


def test_filter_families_by_family_and_subtech_query():
    rust_only = filter_families(family_id='rust')
    assert len(rust_only) == 1
    assert rust_only[0]['id'] == 'rust'

    tauri_matches = filter_families(query='tauri')
    names = [item['name'] for fam in tauri_matches for item in fam['items']]
    assert any('Tauri CLI' in name for name in names)

    assert filter_families(query='olmayan-teknoloji-xyz') == []


def test_detect_item_status_uses_which_callback():
    fake_which = lambda cmd: 'C:\\Tools\\' + cmd + '.exe' if cmd in ('python', 'pyinstaller') else None
    statuses = detect_all_statuses(which=fake_which)
    assert statuses['py-312'] == 'installed'
    assert statuses['py-pyinstaller'] == 'installed'
    assert statuses['go-sdk'] == 'missing'
    assert statuses['py-pyside6'] == 'unknown'
    assert detect_item_status({'id': 'x', 'check_cmd': ()}, which=fake_which) == 'manual'


def test_selected_winget_ids_dedupes_and_skips_sdk_managed():
    ids = selected_winget_ids(['common-vsbuildtools', 'cpp-vsbuildtools', 'flutter-vsbuildtools', 'py-pyinstaller'])
    assert ids == ['Microsoft.VisualStudio.2022.BuildTools']


def test_toolchain_install_worker_cancel_handles_missing_process():
    worker = ToolchainInstallWorker({'winget_ids': [], 'winget_overrides': {}, 'commands': []})
    worker.process = None
    worker.cancel()
    assert worker.abort is True


def test_main_wires_toolchain_dialog_button_without_packpilot_label():
    source = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'Geliştirici Araçları' in source
    assert 'def open_toolchain_tools(self):' in source
    assert 'ToolchainDialog' in source
    assert 'PackPilot Araçları' not in source
    assert 'PackPilotDialog' not in source
