"""Exercise the real verification/Windows launch boundary without running Setup."""
import ctypes
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from nacl.signing import SigningKey
import self_update as updater
import update_verification as verification


@pytest.fixture
def signed_update(tmp_path, monkeypatch):
    key = SigningKey.generate()
    monkeypatch.setattr(verification, 'PUBLIC_KEY', bytes(key.verify_key))
    exe = tmp_path / 'RunDows-1.2.3-Setup-x64.exe'
    exe.write_bytes(b'test installer; never executed')
    manifest = json.dumps(dict(schema=1, app='RunDows', version='1.2.3',
        tag='RunDows-v1.2.3', name=exe.name, size=exe.stat().st_size,
        sha256=hashlib.sha256(exe.read_bytes()).hexdigest())).encode()
    exe.with_name('RunDows-1.2.3-manifest.json').write_bytes(manifest)
    exe.with_name('RunDows-1.2.3-manifest.json.sig').write_text(
        key.sign(manifest).signature.hex(), encoding='ascii')
    return exe, dict(version='1.2.3', tag='RunDows-v1.2.3')


def test_reverifies_signed_bytes_before_launch(signed_update, monkeypatch):
    launch = Mock()
    monkeypatch.setattr(updater.sys, 'platform', 'win32')
    monkeypatch.setattr(updater, '_launch_windows_installer', launch)
    exe, update = signed_update
    updater.launch_verified_installer(exe, update)
    launch.assert_called_once_with(exe.absolute())


@pytest.mark.parametrize('damage', ['installer', 'signature', 'manifest', 'tag'])
def test_invalid_update_never_reaches_windows(signed_update, monkeypatch, damage):
    exe, update = signed_update
    launch = Mock()
    monkeypatch.setattr(updater, '_launch_windows_installer', launch)
    if damage == 'installer':
        # Same length: specifically exercises SHA-256 rather than size alone.
        exe.write_bytes(b'X' * exe.stat().st_size)
    elif damage == 'signature':
        exe.with_name('RunDows-1.2.3-manifest.json.sig').write_text('00' * 64)
    elif damage == 'manifest':
        p = exe.with_name('RunDows-1.2.3-manifest.json')
        p.write_bytes(p.read_bytes() + b' ')
    else:
        update['tag'] = 'RunDows-v9.9.9'
    with pytest.raises(verification.UnsafeUpdate):
        updater.launch_verified_installer(exe, update)
    launch.assert_not_called()


def test_non_windows_never_launches(signed_update, monkeypatch):
    monkeypatch.setattr(updater.sys, 'platform', 'linux')
    launch = Mock()
    monkeypatch.setattr(updater, '_launch_windows_installer', launch)
    with pytest.raises(OSError, match='Windows'):
        updater.launch_verified_installer(*signed_update)
    launch.assert_not_called()


@pytest.fixture
def windows_api(monkeypatch):
    shell = SimpleNamespace(ShellExecuteExW=Mock())
    kernel = SimpleNamespace(CloseHandle=Mock(return_value=True))
    ole = SimpleNamespace(CoInitializeEx=Mock(return_value=0), CoUninitialize=Mock())
    monkeypatch.setattr(ctypes, 'WinDLL', lambda name, **kw:
        {'shell32': shell, 'kernel32': kernel, 'ole32': ole}[name], raising=False)
    if not hasattr(ctypes, 'WinError'):
        monkeypatch.setattr(ctypes, 'WinError', lambda code: OSError(code, 'Windows launch error'), raising=False)
    return shell, kernel, ole


def test_windows_unicode_path_flags_and_handle_cleanup(windows_api, tmp_path):
    shell, kernel, ole = windows_api
    exe = tmp_path / 'Türkçe boşluk' / 'RunDows-1.2.3-Setup-x64.exe'
    def execute(pointer):
        info = pointer._obj
        assert info.lpFile == str(exe)
        assert info.lpDirectory == str(exe.parent)
        assert info.lpVerb == 'open'
        assert info.lpParameters is None
        assert info.fMask == 0x540
        assert info.cbSize == ctypes.sizeof(info)
        info.hProcess = 123
        return True
    shell.ShellExecuteExW.side_effect = execute
    updater._launch_windows_installer(exe)
    kernel.CloseHandle.assert_called_once_with(123)
    ole.CoUninitialize.assert_called_once()


@pytest.mark.parametrize('error', [2, 5, 193, 1223])
def test_windows_launch_failures_and_consent_cancel(windows_api, monkeypatch, error):
    shell, kernel, ole = windows_api
    shell.ShellExecuteExW.return_value = False
    monkeypatch.setattr(ctypes, 'get_last_error', lambda: error, raising=False)
    expected = updater.InstallerLaunchCancelled if error == 1223 else OSError
    with pytest.raises(expected):
        updater._launch_windows_installer(Path('C:/verified/setup.exe'))
    kernel.CloseHandle.assert_not_called()
    ole.CoUninitialize.assert_called_once()


def test_missing_process_handle_does_not_report_success(windows_api):
    shell, kernel, ole = windows_api
    shell.ShellExecuteExW.return_value = True
    with pytest.raises(OSError, match='Windows'):
        updater._launch_windows_installer(Path('C:/verified/setup.exe'))
    kernel.CloseHandle.assert_not_called()
    ole.CoUninitialize.assert_called_once()


def test_existing_com_apartment_is_not_uninitialized(windows_api):
    shell, kernel, ole = windows_api
    ole.CoInitializeEx.return_value = -2147417850
    def execute(pointer):
        pointer._obj.hProcess = 456
        return True
    shell.ShellExecuteExW.side_effect = execute
    updater._launch_windows_installer(Path('C:/verified/setup.exe'))
    kernel.CloseHandle.assert_called_once_with(456)
    ole.CoUninitialize.assert_not_called()
