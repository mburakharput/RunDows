"""RunDows self-update: download three assets and verify before exposing installer."""
import json
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlparse, quote
from rundows.updater.verification import verify_manifest, safe_installer_name
from rundows.updater.verification import verify_installer, UnsafeUpdate

API = "https://api.github.com/repos/mburakharput/uygulama-guncellemeleri/releases?per_page=100"
MAX_PAGES = 20
MAX_MANIFEST = 16384
MAX_SIGNATURE = 1024
MAX_INSTALLER = 1024 * 1024 * 1024

def version_tuple(value):
    parts = value.split(".")
    if len(parts) not in (3, 4) or any(not p.isascii() or not p.isdigit() for p in parts):
        raise UnsafeUpdate("Invalid version")
    return tuple(int(p) for p in parts) + (0,) * (4-len(parts))

def _fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "RunDows-Updater", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as response:
        if urlparse(response.geturl())._replace(query="", fragment="").geturl() != API.split("?")[0]:
            raise UnsafeUpdate("Unexpected release API redirect")
        return json.load(response)

def find_update(current_version):
    current = version_tuple(current_version)
    candidates = []
    # Central repository contains releases from multiple applications.
    # Scan bounded pages rather than assuming RunDows is on the first page.
    for page in range(1, MAX_PAGES + 1):
        releases = _fetch_json(f"{API}&page={page}")
        if not isinstance(releases, list):
            raise UnsafeUpdate("Unexpected release listing")
        if not releases:
            break
        for release in releases:
            tag = release.get("tag_name", "")
            if release.get("draft") or release.get("prerelease") or not tag.startswith("RunDows-v"):
                continue
            version = tag[len("RunDows-v"):]
            try:
                if version_tuple(version) > current:
                    candidates.append((version_tuple(version), release))
            except (ValueError, UnsafeUpdate):
                continue
    if not candidates:
        return None
    _, release = max(candidates, key=lambda x: x[0])
    version = release["tag_name"][len("RunDows-v"):]
    # The manifest/signature names are stable. The installer name is NOT.
    manifest_name = f"RunDows-{version}-manifest.json"
    signature_name = manifest_name + ".sig"
    assets = {}
    for asset in release.get("assets", []):
        name = asset.get("name")
        # Retain all EXE release entries until the signed manifest selects one.
        if name not in (manifest_name, signature_name) and not (
                isinstance(name, str) and name.lower().endswith(".exe")):
            continue
        # Reject unsafe EXE names; fail closed rather than guess between assets.
        if name not in (manifest_name, signature_name):
            safe_installer_name(name)
        if name in assets:
            raise UnsafeUpdate("Duplicate asset name")
        url = asset.get("browser_download_url", "")
        _validate_asset_url(url, release["tag_name"], name)
        assets[name] = url
    if manifest_name not in assets or signature_name not in assets:
        raise UnsafeUpdate("Signed update assets missing")
    return {"tag": release["tag_name"], "version": version, "assets": assets}


def _validate_asset_url(url, tag, name):
    if not isinstance(url, str) or not isinstance(name, str):
        raise UnsafeUpdate("Invalid update asset URL")
    parsed = urlparse(url)
    expected_path = ("/mburakharput/uygulama-guncellemeleri/releases/download/"
                     + tag + "/" + quote(name, safe="-_.~"))
    if (parsed.scheme != "https" or parsed.hostname != "github.com"
            or parsed.port not in (None, 443) or parsed.username is not None
            or parsed.password is not None or parsed.path != expected_path
            or parsed.query or parsed.fragment):
        raise UnsafeUpdate("Invalid update asset URL")


def _download(url, destination, limit):
    req = urllib.request.Request(url, headers={"User-Agent": "RunDows-Updater"})
    with urllib.request.urlopen(req, timeout=60) as response:
        # GitHub release assets redirect to GitHub's asset CDN over HTTPS.
        if urlparse(response.geturl()).scheme != "https":
            raise UnsafeUpdate("Insecure asset redirect")
        advertised = response.headers.get("Content-Length")
        if advertised is not None:
            try:
                advertised_size = int(advertised)
            except (TypeError, ValueError) as exc:
                raise UnsafeUpdate("Invalid download content length") from exc
            if advertised_size < 0 or advertised_size > limit:
                raise UnsafeUpdate("Update exceeds allowed size")
        try:
            with open(destination, "xb") as output:
                count = 0
                while True:
                    chunk = response.read(min(1024*1024, limit-count+1))
                    if not chunk:
                        break
                    count += len(chunk)
                    if count > limit:
                        raise UnsafeUpdate("Update exceeds allowed size")
                    output.write(chunk)
                if advertised is not None and count != advertised_size:
                    raise UnsafeUpdate("Incomplete update download")
        except Exception:
            # Never leave a partially downloaded installer behind.
            Path(destination).unlink(missing_ok=True)
            raise

def download_verified(update):
    # The untrusted release listing can only determine WHERE to fetch signed
    # metadata. It cannot choose an executable to download.
    version = update.get("version")
    if not isinstance(version, str):
        raise UnsafeUpdate("Invalid update version")
    version_tuple(version)
    tag = "RunDows-v" + version
    if update.get("tag") != tag:
        raise UnsafeUpdate("Update tag mismatch")
    assets = update.get("assets")
    if not isinstance(assets, dict):
        raise UnsafeUpdate("Unexpected update asset filenames")
    manifest_name = f"RunDows-{version}-manifest.json"
    signature_name = manifest_name + ".sig"
    if not {manifest_name, signature_name}.issubset(assets):
        raise UnsafeUpdate("Unexpected update asset filenames")
    for name, url in assets.items():
        if name not in (manifest_name, signature_name):
            safe_installer_name(name)
        _validate_asset_url(url, tag, name)
    folder = Path(tempfile.mkdtemp(prefix="RunDows-verified-"))
    try:
        manifest_file = folder / manifest_name
        signature_file = folder / signature_name
        _download(assets[manifest_name], manifest_file, MAX_MANIFEST)
        _download(assets[signature_name], signature_file, MAX_SIGNATURE)
        manifest = verify_manifest(manifest_file, signature_file,
                                   expected_tag=tag, expected_version=version)
        setup_name = manifest["name"]
        # Exact, unique case-insensitive match to the published asset name.
        matches = [(name, url) for name, url in assets.items()
                   if name.casefold() == setup_name.casefold()]
        if len(matches) != 1 or matches[0][0] != setup_name:
            raise UnsafeUpdate("Signed installer asset missing or ambiguous")
        exe = folder / setup_name
        _download(matches[0][1], exe, min(manifest["size"], MAX_INSTALLER))
        verify_installer(exe, manifest_file, signature_file, expected_tag=tag)
        return exe
    except Exception:
        import shutil
        shutil.rmtree(folder, ignore_errors=True)
        raise
