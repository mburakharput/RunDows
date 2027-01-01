"""Reusable background QThread workers extracted from main.py."""

import shutil
import subprocess

from PySide6.QtCore import QThread, Signal

from rundows.services import list_installed_packages
from rundows.services.drivers import install_confirmed_wua_batch


class InventoryWorker(QThread):
    completed = Signal(list, str)

    def run(self):
        try:
            self.completed.emit(list_installed_packages(), '')
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            self.completed.emit([], str(exc))


class TaskWorker(QThread):
    """Run blocking backup and PnPUtil operations off the GUI thread."""

    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, operation, *args):
        super().__init__()
        self.operation = operation
        self.args = args

    def run(self):
        try:
            self.succeeded.emit(self.operation(*self.args))
        except Exception as exc:
            self.failed.emit(str(exc))


class DriverBulkInstallWorker(QThread):
    """Emit coarse steps without pretending to have actual byte progress."""

    step = Signal(int, int, str)
    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, selections, backup):
        super().__init__()
        self.selections = list(selections)
        self.backup = backup

    def run(self):
        try:
            result = install_confirmed_wua_batch(
                self.selections,
                self.backup,
                lambda i, n, stage: self.step.emit(i, n, stage),
            )
            self.succeeded.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))


class ToolchainInstallWorker(QThread):
    """Execute a confirmed toolchain install plan (Winget first, SDK managers second)."""

    output = Signal(str)
    progress = Signal(int, int, str)
    completed = Signal(int, int)

    def __init__(self, plan: dict):
        super().__init__()
        self.plan = plan
        self.abort = False
        self.process: subprocess.Popen | None = None

    def cancel(self):
        self.abort = True
        proc = self.process
        if proc and proc.poll() is None:
            proc.terminate()

    def _run_step(self, cmd: list[str]) -> int | None:
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        self.output.emit('> ' + ' '.join(cmd))
        try:
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                text=True,
                encoding='utf-8',
                errors='replace',
                creationflags=flags,
            )
            for line in self.process.stdout:
                self.output.emit(line.rstrip())
                if self.abort:
                    break
            return self.process.wait()
        except OSError as exc:
            self.output.emit(f'Başlatılamadı: {exc}')
            return None
        finally:
            self.process = None

    def run(self):
        winget_ids = list(self.plan.get('winget_ids') or ())
        overrides = dict(self.plan.get('winget_overrides') or {})
        commands = list(self.plan.get('commands') or ())
        total = len(winget_ids) + len(commands)
        ok = 0
        failed = 0
        step = 0

        for pid in winget_ids:
            if self.abort:
                break
            step += 1
            self.progress.emit(step, total, pid)
            cmd = [
                'winget', 'install', '--id', pid, '--exact', '--source', 'winget',
                '--accept-source-agreements', '--accept-package-agreements',
                '--disable-interactivity',
            ]
            if pid in overrides:
                cmd.extend(['--override', overrides[pid]])
            ret = self._run_step(cmd)
            if ret == 0 and not self.abort:
                ok += 1
            else:
                failed += 1
                self.output.emit(f'İşlem başarısız: {pid} (kod {ret})')

        for entry in commands:
            if self.abort:
                break
            step += 1
            label = entry.get('name') or entry.get('label') or 'Araç'
            self.progress.emit(step, total, label)
            requires_cmd = entry.get('requires_cmd') or entry.get('manager')
            if not shutil.which(requires_cmd):
                failed += 1
                self.output.emit(
                    f'Atlandı ({label}): "{requires_cmd}" PATH üzerinde bulunamadı. '
                    'Yeni SDK kurulduysa uygulamayı/terminali yeniden başlatıp tekrar deneyin.'
                )
                continue
            ret = self._run_step(list(entry['argv']))
            if ret == 0 and not self.abort:
                ok += 1
            else:
                failed += 1
                self.output.emit(f'İşlem başarısız: {label} (kod {ret})')

        self.completed.emit(ok, failed)
