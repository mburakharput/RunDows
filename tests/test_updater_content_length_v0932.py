"""Updater enforces advertised and streamed byte limits without any network requests."""
from io import BytesIO
import pytest
from rundows.updater import self_update
from rundows.updater.verification import UnsafeUpdate

class Response:
    def __init__(self, body, content_length=None, final_url="https://objects.githubusercontent.com/asset"):
        self.stream=BytesIO(body)
        self.headers={} if content_length is None else {"Content-Length":content_length}
        self.final_url=final_url
        self.read_calls=0
    def __enter__(self):
        return self
    def __exit__(self,*args):
        self.stream.close()
    def geturl(self):
        return self.final_url
    def read(self, size):
        self.read_calls+=1
        return self.stream.read(size)

@pytest.mark.parametrize("header",["11","-1","invalid"])
def test_declared_oversize_or_invalid_length_rejected_without_file(monkeypatch,tmp_path,header):
    response=Response(b"abc",header)
    monkeypatch.setattr(self_update.urllib.request,"urlopen",lambda *args,**kwargs:response)
    target=tmp_path/"setup.exe"
    with pytest.raises(UnsafeUpdate):
        self_update._download("https://github.com/file",target,10)
    assert not target.exists()
    assert response.read_calls==0

def test_chunked_body_limit_rejected(monkeypatch,tmp_path):
    monkeypatch.setattr(self_update.urllib.request,"urlopen",
                        lambda *args,**kwargs:Response(b"abcdefghijk"))
    with pytest.raises(UnsafeUpdate,match="allowed size"):
        self_update._download("https://github.com/file",tmp_path/"setup.exe",10)
    assert not (tmp_path/"setup.exe").exists()

def test_valid_stream_download(monkeypatch,tmp_path):
    monkeypatch.setattr(self_update.urllib.request,"urlopen",
                        lambda *args,**kwargs:Response(b"abcd","4"))
    destination=tmp_path/"setup.exe"
    self_update._download("https://github.com/file",destination,10)
    assert destination.read_bytes()==b"abcd"

def test_http_redirect_rejected_without_file(monkeypatch,tmp_path):
    monkeypatch.setattr(self_update.urllib.request,"urlopen",
                        lambda *args,**kwargs:Response(b"data",final_url="http://example.test/file"))
    destination=tmp_path/"setup.exe"
    with pytest.raises(UnsafeUpdate,match="Insecure asset redirect"):
        self_update._download("https://github.com/file",destination,10)
    assert not destination.exists()
