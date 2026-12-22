"""The trusted signed manifest selects ONE installer, never an inferred name."""
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
import pytest

from rundows.updater import self_update
from rundows.updater import verification as uv

VERSION = '0.9.32'
TAG = 'RunDows-v' + VERSION
BASE = f'https://github.com/mburakharput/uygulama-guncellemeleri/releases/download/{TAG}/'
MANIFEST = f'RunDows-{VERSION}-manifest.json'
SIG = MANIFEST + '.sig'


def update_for(*names):
    return {'version': VERSION, 'tag': TAG, 'assets': {
        n: BASE + n for n in (*names, MANIFEST, SIG)
    }}


def signed_test_manifest(folder, name, payload=b'valid setup'):
    from nacl.signing import SigningKey
    key = SigningKey.generate()
    manifest = {'schema':1,'app':'RunDows','version':VERSION,'tag':TAG,
                'name':name,'size':len(payload),'sha256':hashlib.sha256(payload).hexdigest()}
    data = json.dumps(manifest, sort_keys=True).encode('ascii')
    (folder/MANIFEST).write_bytes(data)
    (folder/SIG).write_text(key.sign(data).signature.hex(), encoding='ascii')
    return key.verify_key.encode(), payload


@pytest.mark.parametrize('name', ['RunDows-0.9.32-Setup-x64.exe', 'Ozel-Kurulum-0.9.32.exe'])
def test_two_valid_setup_names_same_version_are_selected_by_signed_manifest(monkeypatch, tmp_path, name):
    key, payload = signed_test_manifest(tmp_path, name)
    monkeypatch.setattr(uv, 'PUBLIC_KEY', key)
    monkeypatch.setattr(self_update.tempfile, 'mkdtemp', lambda **kw: str(tmp_path))
    wrong = 'Other-Setup.exe'
    update = update_for(name,wrong)
    attempted=[]
    def fake_download(url, destination, limit):
        attempted.append(destination.name)
        if destination.name == name:
            destination.write_bytes(payload)
    monkeypatch.setattr(self_update, '_download', fake_download)
    result = self_update.download_verified(update)
    assert result.name == name
    assert attempted == [MANIFEST,SIG,name]
    assert wrong not in attempted


def test_bad_signature_rejected_before_executable_download(monkeypatch, tmp_path):
    name='Custom.exe'
    signed_test_manifest(tmp_path, name)
    monkeypatch.setattr(self_update.tempfile,'mkdtemp',lambda **kw:str(tmp_path))
    attempted=[]
    def fake_download(url, dest, limit):
        attempted.append(dest.name)
    monkeypatch.setattr(self_update, '_download', fake_download)
    with pytest.raises(uv.UnsafeUpdate):
        self_update.download_verified(update_for(name))
    assert attempted == [MANIFEST,SIG]


def test_bad_sha256_rejected_after_download(monkeypatch,tmp_path):
    name='Signed-Setup.exe'
    key, payload=signed_test_manifest(tmp_path,name)
    monkeypatch.setattr(uv,'PUBLIC_KEY',key)
    monkeypatch.setattr(self_update.tempfile,'mkdtemp',lambda **kw:str(tmp_path))
    def fake_download(url,dest,limit):
        if dest.name == name:
            dest.write_bytes(b'wrong setup')
    monkeypatch.setattr(self_update,'_download',fake_download)
    with pytest.raises(uv.UnsafeUpdate,match='checksum'):
        self_update.download_verified(update_for(name))


@pytest.mark.parametrize('name', ['../escape.exe', 'dir/Setup.exe', r'dir\\Setup.exe', 'https://x/a.exe', 'a..exe', 'setup.exe?evil=1'])
def test_signed_manifest_filename_must_be_single_safe_basename(tmp_path,monkeypatch,name):
    key, _=signed_test_manifest(tmp_path,name)
    monkeypatch.setattr(uv,'PUBLIC_KEY',key)
    with pytest.raises(uv.UnsafeUpdate,match='Unsafe installer filename'):
        uv.verify_manifest(tmp_path/MANIFEST,tmp_path/SIG,expected_tag=TAG)


def test_duplicate_matching_assets_rejected_even_for_valid_manifest(tmp_path,monkeypatch):
    key, payload=signed_test_manifest(tmp_path,'Setup.exe')
    monkeypatch.setattr(uv,'PUBLIC_KEY',key)
    monkeypatch.setattr(self_update.tempfile,'mkdtemp',lambda **kw:str(tmp_path))
    def fake_download(url,dest,limit):
        if dest.name.endswith('.exe'):dest.write_bytes(payload)
    monkeypatch.setattr(self_update,'_download',fake_download)
    with pytest.raises(uv.UnsafeUpdate,match='ambiguous'):
        self_update.download_verified(update_for('Setup.exe','setup.exe'))


def test_wrong_manifest_app_or_tag_rejected(tmp_path,monkeypatch):
    from nacl.signing import SigningKey
    key=SigningKey.generate()
    monkeypatch.setattr(uv,'PUBLIC_KEY',key.verify_key.encode())
    for field,value in [('app','OtherApp'),('tag','OtherApp-v0.9.32'),('version','0.9.33')]:
        manifest={'schema':1,'app':'RunDows','version':VERSION,'tag':TAG,'name':'Setup.exe','size':6,'sha256':'a'*64}
        manifest[field]=value
        data=json.dumps(manifest).encode('ascii')
        (tmp_path/MANIFEST).write_bytes(data)
        (tmp_path/SIG).write_text(key.sign(data).signature.hex(),encoding='ascii')
        with pytest.raises(uv.UnsafeUpdate):
            uv.verify_manifest(tmp_path/MANIFEST,tmp_path/SIG,expected_tag=TAG,expected_version=VERSION)
