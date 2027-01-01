"""Read-only Windows startup entries inspector (inspired by BCUninstaller)."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def _read_run_key(winreg, root, subkey: str, scope: str) -> list[dict]:
    items: list[dict] = []
    try:
        with winreg.OpenKey(root, subkey) as key:
            idx = 0
            while True:
                try:
                    name, value, _ = winreg.EnumValue(key, idx)
                    idx += 1
                except OSError:
                    break
                items.append({
                    'name': str(name),
                    'command': str(value),
                    'location': scope,
                    'source': 'registry',
                })
    except OSError:
        pass
    return items


def _read_startup_folder(folder: Path, scope: str) -> list[dict]:
    items: list[dict] = []
    try:
        if not folder.is_dir():
            return items
        for entry in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
            if entry.is_symlink() or not entry.is_file():
                continue
            if entry.name.casefold() == 'desktop.ini':
                continue
            items.append({
                'name': entry.stem,
                'command': str(entry),
                'location': scope,
                'source': 'folder',
            })
    except OSError:
        pass
    return items


def list_startup_entries() -> list[dict]:
    """Return read-only list of Windows startup entries from Registry & Startup folders."""
    if sys.platform != 'win32':
        return []
    import winreg

    entries: list[dict] = []
    entries.extend(_read_run_key(
        winreg, winreg.HKEY_CURRENT_USER,
        r'SOFTWARE\Microsoft\Windows\CurrentVersion\Run', 'HKCU\\Run',
    ))
    entries.extend(_read_run_key(
        winreg, winreg.HKEY_LOCAL_MACHINE,
        r'SOFTWARE\Microsoft\Windows\CurrentVersion\Run', 'HKLM\\Run',
    ))
    entries.extend(_read_run_key(
        winreg, winreg.HKEY_LOCAL_MACHINE,
        r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run', 'HKLM\\WOW6432Node\\Run',
    ))

    appdata = os.environ.get('APPDATA')
    if appdata:
        entries.extend(_read_startup_folder(
            Path(appdata) / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs' / 'Startup',
            'Kullanıcı Başlangıç',
        ))
    programdata = os.environ.get('ProgramData')
    if programdata:
        entries.extend(_read_startup_folder(
            Path(programdata) / 'Microsoft' / 'Windows' / 'Start Menu' / 'Programs' / 'StartUp',
            'Ortak Başlangıç',
        ))
    entries.sort(key=lambda e: (e['location'], e['name'].casefold()))
    return entries
