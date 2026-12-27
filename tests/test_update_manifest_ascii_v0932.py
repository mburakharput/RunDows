"""Signed manifest release version must match updater's ASCII-only version rules."""
import hashlib
import json
import pytest
from rundows.updater import verification as uv

@pytest.mark.parametrize("version", ["٠.9.32", "０.9.32", "0.۹.32", "0.9.32\u0661"])
def test_signed_manifest_rejects_non_ascii_digits(tmp_path, monkeypatch, version):
    class ValidSignature:
        def __init__(self, key):
            pass
        def verify(self, message, signature):
            return message
    monkeypatch.setattr(uv, "VerifyKey", ValidSignature)
    installer = tmp_path / f"RunDows-{version}-Setup-x64.exe"
    installer.write_bytes(b"fake executable used for validation only")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({
        "schema": 1, "app": "RunDows", "version": version,
        "tag": f"RunDows-v{version}", "name": installer.name,
        "size": installer.stat().st_size,
        "sha256": hashlib.sha256(installer.read_bytes()).hexdigest()
    }), encoding="utf-8")
    signature = tmp_path / "manifest.sig"
    signature.write_text("00" * 64, encoding="ascii")
    with pytest.raises(uv.UnsafeUpdate, match="Invalid release version"):
        uv.verify_installer(installer, manifest, signature)

def test_updater_version_parser_rejects_unicode_digits():
    from rundows.updater.self_update import version_tuple
    for version in ("٠.9.32", "０.9.32", "0.۹.32"):
        with pytest.raises(uv.UnsafeUpdate):
            version_tuple(version)
