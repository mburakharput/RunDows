"""Reject unexpected asset names before writing any update download."""
import pytest
from rundows.updater import self_update
from rundows.updater.verification import UnsafeUpdate

def valid_update():
    version="0.9.32"
    return {
        "version":version,
        "tag":"RunDows-v"+version,
        "assets":{
            f"RunDows-{version}-Setup-x64.exe":f"https://github.com/mburakharput/uygulama-guncellemeleri/releases/download/RunDows-v{version}/RunDows-{version}-Setup-x64.exe",
            f"RunDows-{version}-manifest.json":f"https://github.com/mburakharput/uygulama-guncellemeleri/releases/download/RunDows-v{version}/RunDows-{version}-manifest.json",
            f"RunDows-{version}-manifest.json.sig":f"https://github.com/mburakharput/uygulama-guncellemeleri/releases/download/RunDows-v{version}/RunDows-{version}-manifest.json.sig",
        },
    }

@pytest.mark.parametrize("unexpected", ["../escape.exe", "..\\escape.exe", "other.exe"])
def test_rejects_unexpected_asset_name_before_download(monkeypatch, unexpected):
    update=valid_update()
    update["assets"][unexpected]="https://example.invalid/file"
    monkeypatch.setattr(self_update.tempfile,"mkdtemp",lambda **kw: pytest.fail("temp folder created before validation"))
    with pytest.raises(UnsafeUpdate):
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
