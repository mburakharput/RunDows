"""Windows ZIP path validation must reject ambiguous names on all host OSes."""
import zipfile
import tempfile
from pathlib import Path
import pytest
from rundows.services import inspect_backup

@pytest.mark.parametrize("unsafe", [r"x\y.txt", "CON.txt", "NUL", "../evil", "a/../b", "foo:stream", "/absolute/file", "name. "])
def test_windows_unsafe_archive_paths(unsafe):
    with tempfile.TemporaryDirectory() as tmp:
        archive=Path(tmp)/"unsafe.zip"
        with zipfile.ZipFile(archive,"w") as out:
            out.writestr(unsafe,"unsafe")
        if "\\" in unsafe:
            # Ensure a raw malicious ZIP entry, even on Windows where zipfile
            # can normalize the filename during archive creation.
            normalized = unsafe.replace("\\", "/")
            raw = archive.read_bytes()
            raw = raw.replace(normalized.encode(), unsafe.encode())
            archive.write_bytes(raw)
        assert archive.read_bytes().count(unsafe.encode('utf-8')) >= 2, 'Ham ZIP başlıkları beklenen adı içermeli'
        with pytest.raises(ValueError):
            inspect_backup(archive)
