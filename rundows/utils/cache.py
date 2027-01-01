"""Lightweight TTL JSON cache inspired by modern Windows package hubs (e.g. UniGetUI).

Stores bounded, non-sensitive metadata under USER_DIR/cache using atomic temp-file
replacement so repeated scans and dialog opens feel instantaneous.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

from rundows.core.paths import USER_DIR

DEFAULT_CACHE_DIR = USER_DIR / 'cache'
MAX_CACHE_BYTES = 2 * 1024 * 1024


def _cache_path(key: str, cache_dir: Path | None = None) -> Path:
    root = Path(cache_dir) if cache_dir is not None else DEFAULT_CACHE_DIR
    digest = hashlib.sha256(str(key).encode('utf-8')).hexdigest()[:32]
    return root / f'{digest}.json'


def read_cache(key: str, *, max_age_seconds: float = 900.0, cache_dir: Path | None = None, now: float | None = None) -> Any | None:
    """Return cached JSON value if present, valid, and fresher than max_age_seconds."""
    path = _cache_path(key, cache_dir)
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_CACHE_BYTES:
            return None
        payload = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(payload, dict) or payload.get('key') != key:
            return None
        ts = float(payload.get('timestamp', 0.0))
        current = time.time() if now is None else now
        if current < ts or (current - ts) > max_age_seconds:
            return None
        return payload.get('value')
    except (OSError, ValueError, TypeError):
        return None


def write_cache(key: str, value: Any, *, cache_dir: Path | None = None, now: float | None = None) -> bool:
    """Atomically write a JSON-serializable value to the TTL cache."""
    path = _cache_path(key, cache_dir)
    try:
        payload = {
            'key': key,
            'timestamp': time.time() if now is None else now,
            'value': value,
        }
        raw = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        if len(raw) > MAX_CACHE_BYTES:
            return False
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix('.tmp')
        tmp.write_bytes(raw)
        tmp.replace(path)
        return True
    except (OSError, TypeError, ValueError):
        return False


def invalidate_cache(key: str, *, cache_dir: Path | None = None) -> bool:
    """Remove one cache entry if it exists."""
    path = _cache_path(key, cache_dir)
    try:
        if path.is_file() or path.is_symlink():
            path.unlink()
            return True
    except OSError:
        return False
    return False
