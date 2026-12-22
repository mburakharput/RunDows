import tempfile
from pathlib import Path
from rundows.utils.cleanup import clear_owned_downloads


def test_only_dedicated_download_folder_is_cleaned():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        owned = root / 'temp-downloads'
        owned.mkdir()
        (owned / 'installer.exe').write_bytes(b'test')
        (root / 'keep.txt').write_text('keep')
        assert clear_owned_downloads(owned) == 1
        assert not (owned / 'installer.exe').exists()
        assert (root / 'keep.txt').exists()
        assert clear_owned_downloads(root) == 0


def test_symlink_root_is_refused():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        external = root / 'external'
        external.mkdir()
        (external / 'important').write_text('keep')
        link = root / 'temp-downloads'
        try:
            link.symlink_to(external, target_is_directory=True)
        except (OSError, NotImplementedError):
            return
        assert clear_owned_downloads(link) == 0
        assert (external / 'important').exists()
