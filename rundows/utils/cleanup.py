"""Safely remove only RunDows-owned transient downloads.

Winget downloads to locations managed by Windows Package Manager.  Those
locations are deliberately NOT deleted here: shared Temp and package caches
may contain files still in use by other installations.
"""
from pathlib import Path
import shutil


def clear_owned_downloads(path):
    """Remove files only from the dedicated RunDows temp-downloads directory.

    Refuse symlink roots and any directory with the wrong name. Do not follow
    linked subfolders or files while cleaning; unlink them as links.
    """
    root = Path(path)
    if root.name != 'temp-downloads' or root.is_symlink() or not root.exists():
        return 0
    if not root.is_dir():
        return 0
    removed = 0
    for item in root.iterdir():
        try:
            if item.is_symlink() or item.is_file():
                item.unlink()
            elif item.is_dir():
                shutil.rmtree(item)
            else:
                continue
            removed += 1
        except OSError:
            continue
    return removed
