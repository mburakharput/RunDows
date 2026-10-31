"""Reject unexpected asset names before writing any update download."""
import pytest
import self_update
from update_verification import UnsafeUpdate

def valid_update():
    version="0.9.32"
    return {
        "version":version,
        "tag":"RunDows-v"+version,
        "assets":{
            f"RunDows-{version}-Setup-x64.exe":"https://github.com/example/setup",
            f"RunDows-{version}-manifest.json":"https://github.com/example/manifest",
            f"RunDows-{version}-manifest.json.sig":"https://github.com/example/sig",
        },
    }

@pytest.mark.parametrize("unexpected", ["../escape.exe", "..\\escape.exe", "other.exe"])
def test_rejects_unexpected_asset_name_before_download(monkeypatch, unexpected):
    update=valid_update()
    update["assets"][unexpected]="https://example.invalid/file"
    monkeypatch.setattr(self_update.tempfile,"mkdtemp",lambda **kw: pytest.fail("temp folder created before validation"))
    with pytest.raises(UnsafeUpdate, match="asset filenames"):
        self_update.download_verified(update)

def test_rejects_tag_mismatch_before_download(monkeypatch):
    update=valid_update()
    update["tag"]="RunDows-v0.9.33"
    monkeypatch.setattr(self_update.tempfile,"mkdtemp",lambda **kw: pytest.fail("temp folder created before validation"))
    with pytest.raises(UnsafeUpdate, match="tag mismatch"):
        self_update.download_verified(update)

def test_rejects_unicode_version_before_download(monkeypatch):
    update=valid_update()
    update["version"]="٠.9.32"
    monkeypatch.setattr(self_update.tempfile,"mkdtemp",lambda **kw: pytest.fail("temp folder created before validation"))
    with pytest.raises(UnsafeUpdate, match="Invalid version"):
        self_update.download_verified(update)
