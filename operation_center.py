"""Shared presentation state for RunDows operations; no subprocesses are launched here."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import re

_SECRET = re.compile(r"(?i)(password|passwd|token|api[_-]?key|secret|authorization|access[_-]?key)(\s*[:=]\s*)([^\s,;]+)")
_BEARER = re.compile(r"(?i)\bBearer\s+[^\s,;]+")
_STATES = {"queued", "running", "cancelling", "success", "failed", "cancelled", "launched"}
_FINAL = {"success", "failed", "cancelled", "launched"}

def state_label(state, language="tr"):
    labels = {
        "tr": {"queued": "Sırada", "running": "Devam ediyor", "cancelling": "İptal isteniyor", "success": "Başarılı",
               "failed": "Başarısız", "cancelled": "İptal edildi", "launched": "Harici işlem başlatıldı"},
        "en": {"queued": "Queued", "running": "Running", "cancelling": "Cancellation requested", "success": "Completed",
               "failed": "Failed", "cancelled": "Cancelled", "launched": "External uninstaller launched"},
    }
    return labels["en" if language == "en" else "tr"].get(state, str(state))


def redact(value):
    text = str(value or "")
    text = _BEARER.sub("Bearer [REDACTED]", text)
    return _SECRET.sub(lambda m: m.group(1) + m.group(2) + "[REDACTED]", text)

@dataclass
class Operation:
    id: int
    kind: str
    name: str
    state: str = "queued"
    stage: str = "Bekliyor"
    percent: int = 0
    logs: list = field(default_factory=list)
    exit_code: int | None = None

class OperationCenter:
    def __init__(self, max_history=100, max_log_lines=300):
        self.items = []
        self._next = 1
        self.max_history = max_history
        self.max_log_lines = max_log_lines

    def add(self, kind, name):
        item = Operation(self._next, kind, redact(name))
        self._next += 1
        self.items.append(item)
        self._trim()
        return item.id

    def get(self, operation_id):
        return next((i for i in self.items if i.id == operation_id), None)

    def update(self, operation_id, state=None, stage=None, percent=None, exit_code=None):
        item = self.get(operation_id)
        if item is None:
            return False
        if state is not None:
            if state not in _STATES or (item.state in _FINAL and state != item.state):
                return False
            if state == "cancelling" and item.state not in ("running", "cancelling"):
                return False
            item.state = state
        if stage is not None:
            item.stage = redact(stage)
        if percent is not None:
            item.percent = max(0, min(100, int(percent)))
        if exit_code is not None:
            item.exit_code = int(exit_code)
        return True

    def log(self, operation_id, message):
        item = self.get(operation_id)
        if item is None:
            return False
        safe = redact(message)[:4000]
        item.logs.append(safe)
        match = re.search(r"(?i)(?:\b(?:exit\s*code|code|kod)\s*[:= ]\s*)(-?\d+)\b", safe)
        if match:
            item.exit_code = int(match.group(1))
        if len(item.logs) > self.max_log_lines:
            del item.logs[:-self.max_log_lines]
        return True

    def details(self, operation_id, language="tr"):
        item = self.get(operation_id)
        if item is None:
            return ""
        english = language == "en"
        state = state_label(item.state, language)
        if english:
            header = f"{item.kind}: {item.name}\nStatus: {state}\nStage: {item.stage}\nProgress: {item.percent}%"
        else:
            header = f"{item.kind}: {item.name}\nDurum: {state}\nAşama: {item.stage}\nYüzde: {item.percent}%"
        if item.exit_code is not None:
            header += f"\n{'Exit code' if english else 'Çıkış kodu'}: {item.exit_code}"
        return redact(header + "\n" + "\n".join(item.logs))

    def _trim(self):
        while len(self.items) > self.max_history:
            index = next((n for n, item in enumerate(self.items) if item.state in _FINAL), None)
            if index is None:
                break
            self.items.pop(index)
