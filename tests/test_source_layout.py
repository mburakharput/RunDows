"""Regression checks for the canonical package layout and build helpers."""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_only_application_entry_point_is_at_root():
    assert sorted(p.name for p in ROOT.glob('*.py')) == ['main.py']


def test_entry_points_import_canonical_modules():
    expected = {
        'main.py': {
            'rundows.utils.device', 'rundows.utils.history',
            'rundows.updater.self_update', 'rundows.updater.verification',
        },
        'release_tools/sign_release.py': {'rundows.updater.verification'},
    }
    for name, modules in expected.items():
        source = (ROOT / name).read_text(encoding='utf-8-sig')
        tree = ast.parse(source)
        imports = {node.module for node in ast.walk(tree)
                   if isinstance(node, ast.ImportFrom) and node.level == 0}
        assert modules <= imports


def test_build_helpers_are_tracked_source_not_ignored_output():
    for name in ('icon.py', 'version_info.py'):
        helper = ROOT / 'scripts' / 'build' / name
        assert helper.is_file()
        for builder in ('build-windows.ps1',):
            assert f'scripts/build/{name}' in (ROOT / builder).read_text(encoding='utf-8-sig')
    patterns = (ROOT / '.gitignore').read_text(encoding='utf-8').splitlines()
    assert '/build/' in patterns
    assert 'build/' not in patterns


def test_only_canonical_root_launch_and_build_commands_remain():
    assert sorted(p.name for p in ROOT.iterdir()
                  if p.is_file() and p.suffix.lower() in ('.bat', '.ps1')) == [
        'Baslat.bat', 'build-windows.ps1',
    ]
    launcher = (ROOT / 'Baslat.bat').read_text(encoding='utf-8')
    helper = (ROOT / 'scripts' / 'launch.ps1').read_text(encoding='utf-8')
    assert 'scripts\\launch.ps1' in launcher
    assert '$projectRoot = Split-Path -Parent $PSScriptRoot' in helper
    assert "Join-Path $projectRoot 'main.py'" in helper
    assert "Join-Path $projectRoot 'requirements.txt'" in helper
    assert not (ROOT / '.github/workflows/windows-installer.yml').exists()
