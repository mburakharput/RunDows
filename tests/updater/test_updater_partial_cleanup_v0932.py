"""A failed or truncated update download must not leave executable fragments."""
from io import BytesIO
import pytest
from rundows.updater import self_update
from rundows.updater.verification import UnsafeUpdate

class FakeResponse:
    def __init__(self, payload, length=None, fail=False):
        self.stream=BytesIO(payload)
        self.headers={} if length is None else {"Content-Length":str(length)}
        self.fail=fail
        self.calls=0
    def __enter__(self):
        return self
    def __exit__(self,*args):
        self.stream.close()
    def geturl(self):
        return "https://objects.githubusercontent.com/asset"
    def read(self,n):
        self.calls+=1
        if self.fail and self.calls>1:
            raise ConnectionError("network interrupted")
        return self.stream.read(n)

def test_declared_length_truncated_removes_file(monkeypatch,tmp_path):
    monkeypatch.setattr(self_update.urllib.request,"urlopen",
        lambda *args,**kwargs:FakeResponse(b"partial",length=20))
    target=tmp_path/"RunDows-Setup.exe"
    with pytest.raises(UnsafeUpdate,match="Incomplete update download"):
        self_update._download("https://github.com/release",target,100)
    assert not target.exists()

def test_connection_error_removes_file(monkeypatch,tmp_path):
    monkeypatch.setattr(self_update.urllib.request,"urlopen",
        lambda *args,**kwargs:FakeResponse(b"partial",fail=True))
    target=tmp_path/"RunDows-Setup.exe"
    with pytest.raises(ConnectionError):
        self_update._download("https://github.com/release",target,100)
    assert not target.exists()

def test_oversize_stream_removes_file(monkeypatch,tmp_path):
    monkeypatch.setattr(self_update.urllib.request,"urlopen",
        lambda *args,**kwargs:FakeResponse(b"12345678901"))
    target=tmp_path/"RunDows-Setup.exe"
    with pytest.raises(UnsafeUpdate,match="allowed size"):
        self_update._download("https://github.com/release",target,10)
    assert not target.exists()

def test_success_keeps_complete_file(monkeypatch,tmp_path):
    monkeypatch.setattr(self_update.urllib.request,"urlopen",
        lambda *args,**kwargs:FakeResponse(b"verified later",length=14))
    target=tmp_path/"RunDows-Setup.exe"
    self_update._download("https://github.com/release",target,100)
    assert target.read_bytes()==b"verified later"
