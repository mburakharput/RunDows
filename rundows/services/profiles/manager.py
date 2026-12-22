"""Installation profile import, export and validation."""

import json
import os
import re
from pathlib import Path

from rundows.core.paths import USER_DIR

PKG = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._+\-]{1,180}$')


def validate_profile_folders(folders):
    """Paths are reference-only; never read or copy their contents from a profile."""
    if not isinstance(folders, list) or len(folders) > 30:
        raise ValueError('Geçersiz klasör tercihleri')
    result = []
    for folder in folders:
        if not isinstance(folder, str) or not folder or len(folder) > 512 or '\x00' in folder or any(ord(c) < 32 for c in folder):
            raise ValueError('Geçersiz klasör yolu')
        if folder not in result:
            result.append(folder)
    return result


def list_profiles(directory=None):
    directory = Path(directory) if directory is not None else USER_DIR / 'profiles'
    result = []
    if not directory.exists():
        return result
    for path in sorted(directory.glob('*.json')):
        if path.is_symlink() or not path.is_file():
            continue
        try:
            data = read_profile(path)
            result.append((path, data))
        except (ValueError, OSError, TypeError, KeyError):
            continue
    return result


def write_profile(path, data):
    packages = data.get('packages', [])
    if not isinstance(packages, list) or len(packages) > 2000 or any(not isinstance(x, str) or not PKG.fullmatch(x) for x in packages):
        raise ValueError('Geçersiz paket kimliği veya çok fazla paket')
    name = data.get('name', 'Kurulum profili')
    if not isinstance(name, str) or len(name) > 100:
        raise ValueError('Geçersiz profil adı')
    folders = validate_profile_folders(data.get('folders', []))
    obj = {'application': 'RunDows', 'schema': 2, 'name': name, 'packages': sorted(set(packages)), 'folders': folders}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')
    return obj


def read_profile(path):
    if path.stat().st_size > 1024 * 1024:
        raise ValueError('Profil çok büyük')
    obj = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(obj, dict) or obj.get('application') != 'RunDows' or obj.get('schema') not in (1, 2):
        raise ValueError('RunDows profil dosyası değil')
    pkgs = obj.get('packages')
    if not isinstance(pkgs, list) or len(pkgs) > 2000 or any(not isinstance(x, str) or not PKG.fullmatch(x) for x in pkgs):
        raise ValueError('Geçersiz paketler')
    obj['name'] = str(obj.get('name') or 'İçe aktarılan profil')[:100]
    obj['folders'] = validate_profile_folders(obj.get('folders', []))
    return obj
