"""Reusable background QThread workers extracted from main.py."""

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
