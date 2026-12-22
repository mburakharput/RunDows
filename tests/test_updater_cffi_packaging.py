"""Prevent publishing a build that cannot import update verification crypto."""
from pathlib import Path

BUILD = (Path(__file__).resolve().parents[1] / "Windows_Kurulum_Olustur.ps1").read_text(encoding="utf-8")

def test_bundle_native_cffi_backend():
    assert "--hidden-import _cffi_backend" in BUILD
    assert "--collect-all cffi" in BUILD
    assert "--collect-all nacl" in BUILD

def test_builder_checks_native_backend_in_output():
    assert "from nacl.signing import VerifyKey" in BUILD
    assert "-Filter '*_cffi_backend*.pyd'" in BUILD
    assert "if ($cffiBackend.Count -eq 0)" in BUILD
