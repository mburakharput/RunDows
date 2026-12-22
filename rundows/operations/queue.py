"""Serial scheduler for RunDows-owned workers; only GUI thread calls its methods.

The scheduler never starts a subprocess itself. A task is released only when
its QThread emits finished (not when its result signal fires).
"""
from collections import deque


class OperationQueue:
    def __init__(self):
        self.pending = deque()
        self.active_id = None
        self._draining = False

    def submit(self, operation_id, start):
        if operation_id == self.active_id or any(task_id == operation_id for task_id, _ in self.pending):
            raise ValueError(f"Operation already queued or running: {operation_id}")
        if self.active_id is None:
            self.active_id = operation_id
            try:
                start()
            except Exception:
                self.active_id = None
                raise
            return True
        self.pending.append((operation_id, start))
        return False

    def cancel_pending(self, operation_id):
        for index, (task_id, _) in enumerate(self.pending):
            if task_id == operation_id:
                del self.pending[index]
                return True
        return False

    def finish(self, operation_id):
        if operation_id != self.active_id:
            return False
        self.active_id = None
        if self._draining:
            return True
        self._draining = True
        first_error = None
        try:
            while self.active_id is None and self.pending:
                task_id, start = self.pending.popleft()
                self.active_id = task_id
                try:
                    start()
                except Exception as exc:
                    # Unexpected callback failure must not strand later queued tasks.
                    self.active_id = None
                    if first_error is None:
                        first_error = exc
        finally:
            self._draining = False
        if first_error is not None:
            raise first_error
        return True

    def busy(self):
        return self.active_id is not None
