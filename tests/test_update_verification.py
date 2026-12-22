import json
import hashlib
import pytest
from nacl.signing import SigningKey
from rundows.updater import verification as uv


def test_rejects_untrusted_signature(tmp_path):
    installer = tmp_path / "RunDows-0.9.28-Setup-x64.exe"
    installer.write_bytes(b"test-installer")
    manifest = tmp_path / "RunDows-0.9.28-manifest.json"
    manifest.write_text(json.dumps({
        "schema": 1, "app": "RunDows", "version": "0.9.28",
        "tag": "RunDows-v0.9.28", "name": installer.name,
        "size": installer.stat().st_size,
        "sha256": hashlib.sha256(installer.read_bytes()).hexdigest()
    }), encoding="ascii")
    sig = tmp_path / (manifest.name + ".sig")
    sig.write_text(SigningKey.generate().sign(manifest.read_bytes()).signature.hex(), encoding="ascii")
    with pytest.raises(uv.UnsafeUpdate):
        uv.verify_installer(installer, manifest, sig, "RunDows-v0.9.28")


def test_rejects_unsigned_update(tmp_path):
    with pytest.raises(uv.UnsafeUpdate):
        uv.verify_installer(tmp_path / "none.exe", tmp_path / "none.json", tmp_path / "none.sig")
