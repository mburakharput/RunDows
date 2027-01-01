"""Regression tests for self-update discovery and build script."""
from pathlib import Path
from unittest.mock import patch
from rundows.updater import self_update

ROOT = Path(__file__).resolve().parents[2]


def _release(version, assets=True):
    tag = f"RunDows-v{version}"
    names = (
        f"RunDows-{version}-Setup-x64.exe",
        f"RunDows-{version}-manifest.json",
        f"RunDows-{version}-manifest.json.sig",
    )
    return {
        "tag_name": tag, "draft": False, "prerelease": False,
        "assets": [
            {"name": name,
             "browser_download_url": f"https://github.com/mburakharput/uygulama-guncellemeleri/releases/download/{tag}/{name}"}
            for name in names
        ] if assets else [],
    }


def test_next_release_found_on_second_page():
    calls = []
    def lookup(url):
        calls.append(url)
        page = int(url.split("page=")[-1])
        if page == 1:
            return [_release("0.9.28")]
        if page == 2:
            return [_release("0.9.29")]
        return []
    with patch.object(self_update, "_fetch_json", side_effect=lookup):
        item = self_update.find_update("0.9.28")
    assert item["version"] == "0.9.29"
    assert len(calls) == 3


def test_no_update_when_release_not_newer():
    with patch.object(self_update, "_fetch_json", side_effect=[[_release("0.9.28")], []]):
        assert self_update.find_update("0.9.28") is None


def test_builder_leaves_setup_packaging_to_packpilot():
    source = (ROOT / "build-windows.ps1").read_text(encoding="utf-8")
    assert "ISCC.exe" not in source
    assert "windows-build.json" in source
    assert "release-config.json" in source


def test_update_requires_approval_before_download():
    source = (ROOT / "main.py").read_text(encoding="utf-8")
    before = source.split("    def on_self_update_found(", 1)[1].split("    def on_self_update_result(", 1)[0]
    assert "QMessageBox.question" in before
    assert "choice!=QMessageBox.StandardButton.Yes" in before
    assert "self.self_update_worker.start()" in before
