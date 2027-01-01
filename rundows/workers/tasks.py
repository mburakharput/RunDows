"""Reusable background QThread workers extracted from main.py."""

import subprocess

from PySide6.QtCore import QThread, Signal

from rundows.services import list_installed_packages
from rundows.services.drivers import install_confirmed_wua_batch
from rundows.services.packages.toolchains import (
    build_step_command,
    get_fresh_windows_env,
    is_already_installed_winget,
    resolve_executable,
    strip_ansi,
)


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
    """Execute a confirmed toolchain install plan safely on Windows.

    - Refreshes Machine+User PATH from the registry after Winget SDK steps.
    - Wraps .cmd/.bat shims safely via cmd.exe /d /s /c.
    - Skips Microsoft Store Python alias stubs.
    - Treats winget already-installed / no-newer-version codes as success.
    - Guards against cancel-before-spawn race conditions.
    """

    output = Signal(str)
    progress = Signal(int, int, str)
    completed = Signal(int, int)
    summary = Signal(int, int, int, int)  # ok, already_installed, skipped, failed

    def __init__(self, plan: dict):
        super().__init__()
        self.plan = plan
        self.abort = False
        self.process: subprocess.Popen | None = None

    def cancel(self):
        self.abort = True
        proc = self.process
        if proc and proc.poll() is None:
            try:
                proc.terminate()
            except OSError:
                pass

    def _run_step(self, argv: list[str], *, env: dict[str, str]) -> tuple[int | None, str]:
        if self.abort:
            return None, ''
        try:
            resolved = build_step_command(argv, env_path=env.get('PATH', ''))
        except (FileNotFoundError, ValueError) as exc:
            self.output.emit(f'Komut hazırlanamadı: {exc}')
            return None, str(exc)
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        self.output.emit('> ' + ' '.join(argv))
        collected: list[str] = []
        try:
            proc = subprocess.Popen(
                resolved,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                env=env,
                text=True,
                encoding='utf-8',
                errors='replace',
                creationflags=flags,
            )
            self.process = proc
            if self.abort and proc.poll() is None:
                try:
                    proc.terminate()
                except OSError:
                    pass
            if proc.stdout is not None:
                for raw_line in proc.stdout:
                    clean = strip_ansi(raw_line)
                    if clean:
                        collected.append(clean)
                        self.output.emit(clean)
                    if self.abort:
                        break
            ret = proc.wait()
            return ret, '\n'.join(collected[-40:])
        except OSError as exc:
            self.output.emit(f'Başlatılamadı: {exc}')
            return None, str(exc)
        finally:
            self.process = None

    def run(self):
        winget_ids = list(self.plan.get('winget_ids') or ())
        overrides = dict(self.plan.get('winget_overrides') or {})
        commands = list(self.plan.get('commands') or ())
        total = len(winget_ids) + len(commands)
        ok = 0
        already = 0
        skipped = 0
        failed = 0
        step = 0

        env = get_fresh_windows_env()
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
            ret, out_tail = self._run_step(cmd, env=env)
            if self.abort:
                break
            if ret == 0:
                ok += 1
            elif is_already_installed_winget(ret, out_tail):
                already += 1
                self.output.emit(f'Zaten kurulu / güncel: {pid}')
            else:
                failed += 1
                self.output.emit(f'İşlem başarısız: {pid} (kod {ret})')

        # Refresh PATH after Winget installs so newly installed SDKs are found immediately.
        env = get_fresh_windows_env()
        for entry in commands:
            if self.abort:
                break
            step += 1
            label = entry.get('name') or entry.get('label') or 'Araç'
            self.progress.emit(step, total, label)
            requires_cmd = entry.get('requires_cmd') or entry.get('manager')
            if not resolve_executable(requires_cmd, env_path=env.get('PATH', '')):
                skipped += 1
                self.output.emit(
                    f'Atlandı ({label}): "{requires_cmd}" PATH üzerinde bulunamadı. '
                    'Yeni SDK kurulduysa uygulamayı/bilgisayarı yeniden başlatıp tekrar deneyin.'
                )
                continue
            ret, out_tail = self._run_step(list(entry['argv']), env=env)
            if self.abort:
                break
            if ret == 0:
                ok += 1
            else:
                failed += 1
                hint = ''
                low = out_tail.casefold()
                if 'externally-managed-environment' in low:
                    hint = ' (İpucu: venv veya --break-system-packages yerine sanal ortam kullanın.)'
                elif 'link.exe' in low or 'msvc' in low:
                    hint = ' (İpucu: Visual Studio Build Tools C++ iş yükünü kurup tekrar deneyin.)'
                self.output.emit(f'İşlem başarısız: {label} (kod {ret}){hint}')

        self.summary.emit(ok, already, skipped, failed)
        self.completed.emit(ok + already, failed + skipped)
