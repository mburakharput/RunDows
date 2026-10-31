"""Qt integration: running workers prevent window closure without forced termination."""
import os
import pytest

def test_real_qt_shutdown_is_blocked_until_worker_finishes(monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtCore import QThread
    from PySide6.QtWidgets import QApplication, QMessageBox, QMainWindow
    from main import Main

    app=QApplication.instance() or QApplication([])
    # Avoid Main.__init__: it starts unrelated background tasks on real Windows.
    win=Main.__new__(Main)
    QMainWindow.__init__(win)
    win.language='tr'
    class Worker(QThread):
        def __init__(self):
            super().__init__()
            self.busy=True
        def isRunning(self):
            return self.busy

    worker=Worker()
    win._active_task=worker
    messages=[]
    monkeypatch.setattr(QMessageBox,"information",lambda *args: messages.append(args))
    try:
        win.show()
        app.processEvents()
        win.close()
        assert win.isVisible()
        assert messages
        assert worker.busy
        worker.busy=False
        win.close()
        app.processEvents()
        assert not win.isVisible()
    finally:
        worker.busy=False
        win.close()


def test_real_qt_retained_worker_survives_reference_replacement():
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtCore import QThread
    from PySide6.QtWidgets import QApplication, QMainWindow
    from main import Main
    app=QApplication.instance() or QApplication([])
    # Avoid Main.__init__: it starts unrelated background tasks on real Windows.
    win=Main.__new__(Main)
    QMainWindow.__init__(win)
    win.language='tr'
    try:
        worker=QThread()
        win.retain_worker(worker)
        assert worker in win._retained_workers
        win.self_update_worker=worker
        win.self_update_worker=None
        assert worker in win._retained_workers
        worker.finished.emit()
        app.processEvents()
        assert worker not in win._retained_workers
    finally:
        win.close()
