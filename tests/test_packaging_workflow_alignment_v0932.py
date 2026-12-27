"""Manual CI and local Windows packaging must use the same verified builder."""
from pathlib import Path
import json
import re

ROOT=Path(__file__).resolve().parents[1]

def test_manual_workflow_reuses_verified_local_build():
    workflow=(ROOT/".github/workflows/windows-installer.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch:" in workflow
    assert "Windows_Kurulum_Olustur.ps1" in workflow
    assert "Requested version, release-config.json and main.py must match." in workflow
    assert "actions/upload-artifact@v4" in workflow
    assert "gh release create" not in workflow
    assert "PyInstaller --noconfirm" not in workflow

def test_release_config_matches_source_and_trusted_verifier():
    cfg=json.loads((ROOT/"release-config.json").read_text(encoding="utf-8"))
    source=(ROOT/"main.py").read_text(encoding="utf-8")
    verifier=(ROOT/"rundows/updater/verification.py").read_text(encoding="utf-8")
    match=re.search(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']',source,re.M)
    assert match and match.group(1)==cfg["version"]
    assert cfg["repository"]=="mburakharput/uygulama-guncellemeleri"
    assert cfg["asset_prefix"]=="RunDows"
    assert cfg["tag_prefix"]=="RunDows-v"
    assert cfg["signing_public_key"] in verifier
