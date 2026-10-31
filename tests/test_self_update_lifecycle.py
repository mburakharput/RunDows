"""Run production updater methods in a small Qt harness, without system operations."""
import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PySide6.QtCore import QObject, QThread, QTimer, Signal, Slot, QEventLoop
from PySide6.QtWidgets import QApplication
import self_update

SOURCE = (Path(__file__).resolve().parents[1] / 'main.py').read_text(encoding='utf-8')
TREE = ast.parse(SOURCE)
MAIN = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == 'Main')


@pytest.fixture(scope='module')
def app():
    return QApplication.instance() or QApplication([])


def production_method(name, namespace):
    method = next(n for n in MAIN.body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module(body=[method], type_ignores=[]), 'main.py', 'exec'), namespace)
    return namespace[name]


def harness(monkeypatch, tmp_path, choice=True):
    messages = SimpleNamespace(StandardButton=SimpleNamespace(Yes=1, No=2),
        question=Mock(return_value=1 if choice else 2), warning=Mock())
    namespace = dict(Path=Path, QMessageBox=messages, translate=lambda s, lang: s,
        safe_failure_detail=str, QThread=QThread, QTimer=SimpleNamespace(singleShot=Mock()))
    target = SimpleNamespace(language='tr', setEnabled=Mock(), close=Mock(),
        finish_self_update_shutdown=Mock(), statusBar=Mock(return_value=SimpleNamespace(showMessage=Mock())))
    installer = tmp_path / 'verified' / 'RunDows-1.2.3-Setup-x64.exe'
    installer.parent.mkdir()
    installer.write_bytes(b'not executed')
    result = dict(installer=str(installer), update=dict(version='1.2.3', tag='RunDows-v1.2.3'))
    launch = Mock()
    monkeypatch.setattr(self_update, 'launch_verified_installer', launch)
    return production_method('on_self_update_result', namespace), target, result, launch, messages, namespace


def test_success_preserves_assets_and_requests_safe_shutdown(monkeypatch, tmp_path):
    callback, target, result, launch, messages, ns = harness(monkeypatch, tmp_path)
    callback(target, result, '')
    launch.assert_called_once_with(Path(result['installer']), result['update'])
    assert target._self_update_exit_pending
    target.setEnabled.assert_called_once_with(False)
    target.finish_self_update_shutdown.assert_called_once()
    assert Path(result['installer']).exists()
    messages.warning.assert_not_called()


@pytest.mark.parametrize('failure', [OSError('access denied'), self_update.InstallerLaunchCancelled('cancel')])
def test_launch_failure_or_windows_cancel_keeps_app_open(monkeypatch, tmp_path, failure):
    callback, target, result, launch, messages, ns = harness(monkeypatch, tmp_path)
    launch.side_effect = failure
    callback(target, result, '')
    target.finish_self_update_shutdown.assert_not_called()
    target.close.assert_not_called()
    target.setEnabled.assert_not_called()
    assert not Path(result['installer']).parent.exists()
    if isinstance(failure, self_update.InstallerLaunchCancelled):
        messages.warning.assert_not_called()
        target.statusBar().showMessage.assert_called_once()
    else:
        messages.warning.assert_called_once()


def test_user_declines_without_launching(monkeypatch, tmp_path):
    callback, target, result, launch, messages, ns = harness(monkeypatch, tmp_path, False)
    callback(target, result, '')
    launch.assert_not_called()
    target.finish_self_update_shutdown.assert_not_called()
    assert not Path(result['installer']).parent.exists()


def test_verification_worker_error_keeps_app_open(monkeypatch, tmp_path):
    callback, target, result, launch, messages, ns = harness(monkeypatch, tmp_path)
    callback(target, None, 'bad signature')
    launch.assert_not_called()
    target.finish_self_update_shutdown.assert_not_called()
    messages.warning.assert_called_once()


def test_shutdown_polls_all_workers_without_finished_signal_race(monkeypatch, tmp_path):
    callback, target, result, launch, messages, ns = harness(monkeypatch, tmp_path)
    shutdown = production_method('finish_self_update_shutdown', ns)
    # The updater can have finished while another retained operation is active.
    updater, other = Mock(), Mock()
    updater.wait.return_value = True
    other.wait.side_effect = [False, True]
    target.findChildren = Mock(return_value=[updater])
    target._retained_workers = {other}
    shutdown(target)
    target.close.assert_not_called()
    ns['QTimer'].singleShot.assert_called_once_with(100, target.finish_self_update_shutdown)
    shutdown(target)
    target.close.assert_called_once()
    assert all(call.args == (0,) for call in other.wait.call_args_list)


@pytest.mark.parametrize('failed', [False, True])
def test_real_qthread_result_delivered_after_join(app, monkeypatch, failed):
    worker_node = next(n for n in TREE.body if isinstance(n, ast.ClassDef) and n.name == 'SelfUpdateWorker')
    ns = dict(QThread=QThread, Signal=Signal, Slot=Slot)
    exec(compile(ast.Module(body=[worker_node], type_ignores=[]), 'main.py', 'exec'), ns)
    def find(version):
        if failed:
            raise ValueError('bad signature')
        return {'version': '1.2.3'}
    monkeypatch.setattr(self_update, 'find_update', find)
    worker = ns['SelfUpdateWorker'](current='1.0.0')
    observations = []
    class Receiver(QObject):
        @Slot(object, str)
        def receive(self, result, error):
            observations.append((result, error, worker.wait(0), QThread.currentThread() == app.thread()))
            loop.quit()
    receiver = Receiver()
    worker.finished_check.connect(receiver.receive)
    loop = QEventLoop()
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(5000)
    worker.start()
    loop.exec()
    assert worker.wait(5000)
    expected = (None, 'bad signature') if failed else ({'version': '1.2.3'}, '')
    assert observations == [(*expected, True, True)]


def test_duplicate_result_cannot_launch_a_second_installer(monkeypatch, tmp_path):
    callback, target, result, launch, messages, ns = harness(monkeypatch, tmp_path)
    target._self_update_exit_pending = True
    callback(target, result, '')
    launch.assert_not_called()
    messages.question.assert_not_called()
    assert Path(result['installer']).exists()
