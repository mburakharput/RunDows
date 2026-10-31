"""The release signer must hash large setup files without read_bytes()."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIGNER = ROOT / "release_tools" / "sign_release.py"

def test_installer_is_hashed_incrementally():
    source = SIGNER.read_text(encoding="utf-8")
    tree = ast.parse(source)
    assert "installer.read_bytes()" not in source
    assert "source.read(1024 * 1024)" in source
    assert "digest.update(chunk)" in source
    assert '"size": size' in source
    assert '"sha256": digest.hexdigest()' in source
    assert any(isinstance(node, ast.With) for node in ast.walk(tree))

def test_signed_manifest_contract_is_unchanged():
    source = SIGNER.read_text(encoding="utf-8")
    for field in ('"schema": 1', '"app": "RunDows"', '"tag": "RunDows-v" + version',
                  '"name": expected', 'key.sign(payload)', 'VerifyKey('):
        assert field in source
