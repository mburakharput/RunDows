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
            start()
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
        try:
            while self.active_id is None and self.pending:
                task_id, start = self.pending.popleft()
                self.active_id = task_id
                try:
                    start()
                except Exception:
                    # Keep the queue usable if an unexpected callback raises.
                    self.active_id = None
                    raise
        finally:
            self._draining = False
        return True

    def busy(self):
        return self.active_id is not None
