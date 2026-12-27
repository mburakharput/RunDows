"""Portable builder must not produce or publish a Windows installer."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / 'build-windows.ps1').read_text(encoding='utf-8')


def test_builder_requires_version_and_validates_before_work():
    assert '[string]$Version' in SCRIPT
    assert 'IsNullOrWhiteSpace($Version)' in SCRIPT
    assert '0-65535' in SCRIPT
    assert SCRIPT.index("IsNullOrWhiteSpace($Version)") < SCRIPT.index('pip install')


def test_builder_stamps_app_and_windows_product_versions():
    assert "'main.py'" in SCRIPT
    assert "'release-config.json'" in SCRIPT
    assert "'scripts/build/version_info.py'" in SCRIPT
    assert '--version-file $versionResource' in SCRIPT
    assert 'VersionInfo' in SCRIPT
    assert 'ProductVersion' in SCRIPT
    assert 'WriteAllBytes($mainFile,$originalMain)' in SCRIPT
    assert 'WriteAllBytes($releaseFile,$originalRelease)' in SCRIPT


def test_builder_outputs_clean_dist_and_explicit_main_exe():
    assert 'Remove-Item -LiteralPath $dist -Recurse -Force' in SCRIPT
    assert "'RunDows.exe'" in SCRIPT
    assert "'windows-build.json'" in SCRIPT
    assert "executable = 'RunDows.exe'" in SCRIPT
    assert 'Move-Item -Destination $dist' in SCRIPT


def test_builder_keeps_tests_and_native_runtime_and_avoids_setup():
    assert '-m pytest' in SCRIPT
    assert '--hidden-import _cffi_backend' in SCRIPT
    assert '--collect-all nacl' in SCRIPT
    assert "'assets'" in SCRIPT
    assert 'Inno Setup çalıştırmaz' not in SCRIPT  # no invoked commands
    assert 'ISCC.exe' not in SCRIPT
    assert 'PM_INNO_SETUP_SCRIPT' not in SCRIPT
    assert 'gh release' not in SCRIPT
    assert 'Start-Process' not in SCRIPT
    assert 'exit 1' in SCRIPT
