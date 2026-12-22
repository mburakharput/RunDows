"""Local driver backup inspection and cautious Windows driver restoration.

No remote downloads. Never executes arbitrary installer files. A driver must be
signed and explicitly matched to a currently connected device before use.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

HARDWARE_RE = re.compile(r'(?i)(?:PCI\\VEN_[0-9A-F]{4}&DEV_[0-9A-F]{4}|USB\\VID_[0-9A-F]{4}&PID_[0-9A-F]{4})(?:&[A-Z0-9_]+)*')


def list_backup_infs(folder: Path):
    folder = Path(folder).resolve(strict=True)
    if not folder.is_dir():
        raise ValueError('Sürücü yedek klasörü bulunamadı.')
    files = []
    for p in folder.rglob('*'):
        if p.is_symlink():
            continue
        if p.is_file() and p.suffix.lower() == '.inf' and p.resolve().is_relative_to(folder):
            files.append(p)
        if len(files) > 2000:
            raise ValueError('Yedek klasöründe çok fazla INF dosyası var.')
    return sorted(files, key=lambda p: str(p).casefold())


def inspect_inf(path: Path, root: Path):
    root = Path(root).resolve(strict=True); path = Path(path).resolve(strict=True)
    if not path.is_relative_to(root) or path.suffix.lower() != '.inf':
        raise ValueError('INF dosyası seçili yedek klasöründe değil.')
    if path.stat().st_size > 5 * 1024 * 1024:
        raise ValueError('INF dosyası beklenenden büyük.')
    data = path.read_bytes()
    if data.startswith((b'\xff\xfe', b'\xfe\xff')):
        text = data.decode('utf-16', errors='replace')
    else:
        text = data.decode('utf-8-sig', errors='replace')
        if text.count('\ufffd') > 15:
            text = data.decode('cp1252', errors='replace')
    ids = sorted(set(m.group(0).upper() for m in HARDWARE_RE.finditer(text)))
    return {'path': str(path), 'relative': str(path.relative_to(root)), 'size': len(data), 'hardware_ids': ids}


def match_connected_hardware(ids, devices):
    hardware = '\n'.join(' '.join(str(v) for v in (d.get('hardware_ids', ''), d.get('instance_id', ''))) for d in devices).upper()
    return [value for value in ids if value in hardware]


def signature_status(inf: Path):
    """Only diagnostic: driver packages may be catalog-signed rather than INF-signed."""
    if sys.platform != 'win32':
        return 'Yalnızca Windows üzerinde kontrol edilir'
    return 'Dijital imza PnPUtil tarafından kurulumda denetlenir'


def install_matched_inf(inf: Path, folder: Path, confirmed_ids, current_devices):
    """Install only a locally backed-up, hardware-matched INF after UI consent.
    Windows performs catalog/signature enforcement. No unsigned bypasses.
    """
    if sys.platform != 'win32':
        raise OSError('Yalnızca Windows üzerinde desteklenir.')
    record = inspect_inf(inf, folder)
    matches = match_connected_hardware(record['hardware_ids'], current_devices)
    if not matches or set(confirmed_ids) != set(matches):
        raise ValueError('Bağlı donanım uyumu yeniden doğrulanamadı; yükleme iptal edildi.')
    p = subprocess.run(['pnputil', '/add-driver', str(Path(record['path'])), '/install'],
                       capture_output=True, text=True, errors='replace', timeout=180,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if p.returncode:
        raise OSError((p.stderr or p.stdout or f'PnPUtil hata kodu {p.returncode}')[-2000:])
    return p.stdout[-3000:]
