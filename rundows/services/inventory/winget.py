"""Installed package list read through winget export."""

import json
import subprocess
import sys

from rundows.core.paths import USER_DIR
from rundows.core.constants import PKG


def list_installed_packages():
    if sys.platform != 'win32':
        raise OSError('Winget yalnızca Windows üzerinde kullanılabilir')
    USER_DIR.mkdir(parents=True, exist_ok=True)
    p = subprocess.run(['winget', 'export', '--output', str(USER_DIR / 'temp-export.json'), '--accept-source-agreements'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=90,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    temp = USER_DIR / 'temp-export.json'
    try:
        if p.returncode or not temp.exists():
            raise OSError(p.stderr or p.stdout or 'winget export başarısız')
        data = json.loads(temp.read_text(encoding='utf-8-sig'))
        return sorted({pkg['PackageIdentifier'] for source in data.get('Sources', []) for pkg in source.get('Packages', []) if PKG.fullmatch(pkg.get('PackageIdentifier', ''))})
    finally:
        temp.unlink(missing_ok=True)
