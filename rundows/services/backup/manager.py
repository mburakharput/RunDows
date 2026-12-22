"""List ZIP backup files from a user-chosen folder."""

from pathlib import Path


def list_backups(folder):
    """List ZIP files from a user-chosen folder (no recursive scanning)."""
    folder = Path(folder)
    if not folder.is_dir():
        return []
    return sorted((p for p in folder.glob('*.zip') if p.is_file() and not p.is_symlink()),
                  key=lambda p: p.stat().st_mtime, reverse=True)
