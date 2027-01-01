"""Do not create temp directories or download tampered update asset URLs."""
import pytest
from rundows.updater import self_update
from rundows.updater.verification import UnsafeUpdate

def update_info():
    version = "0.9.32"
    tag = "RunDows-v" + version
    names = (
        f"RunDows-{version}-Setup-x64.exe",
        f"RunDows-{version}-manifest.json",
        f"RunDows-{version}-manifest.json.sig",
    )
    base = f"https://github.com/mburakharput/uygulama-guncellemeleri/releases/download/{tag}/"
    return {"version":version,"tag":tag,"assets":{name:base+name for name in names}}

@pytest.mark.parametrize("url", [
    "http://github.com/mburakharput/uygulama-guncellemeleri/releases/download/RunDows-v0.9.32/file.exe",
    "https://example.com/update.exe",
    "https://github.com.evil.test/file",
    "https://github.com:444/mburakharput/uygulama-guncellemeleri/releases/download/RunDows-v0.9.32/file.exe",
    "https://github.com/mburakharput/uygulama-guncellemeleri/releases/download/RunDows-v0.9.32/file.exe?other=1",
])
def test_tampered_asset_url_rejected_before_temp_directory(monkeypatch,url):
    update=update_info()
    name=next(iter(update["assets"]))
    update["assets"][name]=url
    monkeypatch.setattr(self_update.tempfile,"mkdtemp",lambda **kw: pytest.fail("Created temp dir before URL validation"))
    with pytest.raises(UnsafeUpdate,match="Invalid update asset URL"):
        self_update.download_verified(update)

def test_valid_asset_urls_reach_download_stage(monkeypatch,tmp_path):
    update=update_info()
    monkeypatch.setattr(self_update.tempfile,"mkdtemp",lambda **kw: str(tmp_path / "verified"))
    from pathlib import Path
    (tmp_path / "verified").mkdir()
    paths=[]
    def fake_download(url,destination,limit):
        paths.append((url,destination.name))
        destination.write_bytes(b"test")
    monkeypatch.setattr(self_update,"_download",fake_download)
    monkeypatch.setattr(self_update,"verify_manifest",lambda *args,**kwargs: {"name":"RunDows-0.9.32-Setup-x64.exe", "size":4})
    monkeypatch.setattr(self_update,"verify_installer",lambda *args,**kwargs: None)
    result=self_update.download_verified(update)
    assert result.name=="RunDows-0.9.32-Setup-x64.exe"
    assert len(paths)==3
