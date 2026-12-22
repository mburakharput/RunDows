"""File backup, ZIP archive inspection and safe restore."""

import hashlib
import os
import shutil
import struct
import zipfile
from pathlib import Path

MAX_FILES = 10000
MAX_BYTES = 8 * 1024 * 1024 * 1024


def select_safe_paths(path):
    p = path.resolve(strict=True)
    if not p.is_dir() or p.is_symlink():
        raise ValueError('Kaynak geçerli bir klasör olmalı')
    return p


def safe_backup(source, archive):
    source = select_safe_paths(source); archive = archive.resolve()
    if archive == source or source in archive.parents:
        raise ValueError('Yedek dosyası kaynak klasörün içinde olamaz')
    if archive.exists():
        raise ValueError('Hedef dosya mevcut, başka ad seç')
    files = []; total = 0
    for root, dirs, names in os.walk(source, followlinks=False):
        here = Path(root)
        dirs[:] = [d for d in dirs if not (here / d).is_symlink()]
        for name in names:
            p = here / name
            if p.is_symlink() or not p.is_file():
                continue
            if p.resolve() == archive:
                continue
            size = p.stat().st_size; total += size
            if len(files) >= MAX_FILES or total > MAX_BYTES:
                raise ValueError('Yedek sınırı aşıldı (10.000 dosya / 8 GiB)')
            files.append((p, p.relative_to(source).as_posix()))
    archive.parent.mkdir(parents=True, exist_ok=True)
    tmp = archive.with_name(archive.name + '.partial')
    try:
        with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED, compresslevel=4, allowZip64=True) as z:
            for path, name in files:
                z.write(path, name)
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None:
                raise ValueError('Yedek doğrulanamadı')
        tmp.replace(archive)
    finally:
        tmp.unlink(missing_ok=True)
    return len(files)


def validate_raw_zip_filenames(archive, z):
    """Reject raw ZIP entry names that ZipInfo normalizes on Windows."""
    with Path(archive).open('rb') as stream:
        stream.seek(z.start_dir)
        for entry in z.infolist():
            header = stream.read(46)
            if len(header) != 46 or header[:4] != b'PK\x01\x02':
                raise ValueError('Geçersiz ZIP merkez dizini')
            name_len, extra_len, comment_len = struct.unpack_from('<HHH', header, 28)
            raw_name = stream.read(name_len)
            if len(raw_name) != name_len:
                raise ValueError('Eksik ZIP dosya adı')
            if b'\\' in raw_name or b'\x00' in raw_name:
                raise ValueError('Güvensiz ham ZIP dosya yolu')
            stream.seek(extra_len + comment_len, 1)
            pos = stream.tell()
            stream.seek(entry.header_offset)
            local = stream.read(30)
            if len(local) != 30 or local[:4] != b'PK\x03\x04':
                raise ValueError('Geçersiz ZIP yerel başlığı')
            local_len, local_extra = struct.unpack_from('<HH', local, 26)
            local_name = stream.read(local_len)
            if len(local_name) != local_len or local_name != raw_name:
                raise ValueError('ZIP dosya adı uyuşmuyor')
            stream.seek(pos)


def inspect_backup(archive, target=None):
    """Read-only ZIP inspection. Validate every entry before allowing restoration."""
    archive = Path(archive)
    if not zipfile.is_zipfile(archive):
        raise ValueError('Geçersiz ZIP dosyası')
    files = []; seen = set(); total = 0
    root = Path(target).resolve() if target is not None else None
    with zipfile.ZipFile(archive) as z:
        validate_raw_zip_filenames(archive, z)
        entries = z.infolist()
        if len(entries) > MAX_FILES:
            raise ValueError('Arşivde çok fazla dosya var')
        for item in entries:
            name = item.filename
            relative = Path(name)
            parts = name.rstrip('/').split('/')
            if ((not name or name.startswith(('/', '\\')) or '\\' in name or ':' in name
                 or any(x in ('..', '') for x in parts) or any(x.endswith(('.', ' ')) for x in parts)
                 or any(x.upper().split('.')[0] in {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(1, 10)), *(f'LPT{i}' for i in range(1, 10))} for x in parts))):
                raise ValueError('Güvensiz dosya yolu: ' + name)
            mode = (item.external_attr >> 16) & 0o170000
            if mode in (0o120000, 0o060000, 0o020000):
                raise ValueError('Bağlantı veya özel dosya desteklenmiyor')
            collision = '/'.join(parts).casefold()
            if collision in seen:
                raise ValueError('Arşivde çakışan yollar')
            seen.add(collision)
            total += item.file_size
            if total > MAX_BYTES:
                raise ValueError('Arşiv boyutu güvenlik sınırını aşıyor')
            if item.file_size > max(1024 * 1024, item.compress_size * 500):
                raise ValueError('Olağandışı sıkıştırma oranı')
            if root:
                dest = (root / relative).resolve()
                if not dest.is_relative_to(root):
                    raise ValueError('Dosya hedef dışına taşıyor')
                if not item.is_dir() and (dest.exists() or dest.is_symlink()):
                    raise ValueError('Mevcut dosyanın üzerine yazılmayacak: ' + str(dest))
            if not item.is_dir():
                files.append({'path': name, 'size': item.file_size})
    return {'count': len(files), 'bytes': total, 'files': files, 'sha256': hash_file(archive)}


def hash_file(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for data in iter(lambda: f.read(1024 * 1024), b''):
            h.update(data)
    return h.hexdigest()


def restore_backup(archive, target):
    target = Path(target).resolve()
    archive = Path(archive).resolve()
    result = inspect_backup(archive, target)
    if target == archive.parent or target in archive.parents:
        raise ValueError('Geri yükleme klasörü yedek dosyasını içeremez')
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for entry in result['files']:
            dest = target / entry['path']
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(entry['path']) as src, dest.open('xb') as dst:
                shutil.copyfileobj(src, dst)
    return result['count']
