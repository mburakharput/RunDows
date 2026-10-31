"""RunDows self-update: download three assets and verify before exposing installer."""
import json
import sys
import tempfile
import urllib.request
from pathlib import Path
from urllib.parse import urlparse
from update_verification import verify_installer, UnsafeUpdate

API = "https://api.github.com/repos/mburakharput/uygulama-guncellemeleri/releases?per_page=100"
MAX_PAGES = 20
MAX_MANIFEST = 16384
MAX_SIGNATURE = 1024
MAX_INSTALLER = 1024 * 1024 * 1024

class InstallerLaunchCancelled(OSError):
    """Windows consent was cancelled; the application must stay open."""

def launch_verified_installer(installer, update):
    """Reverify immediately before requesting a synchronous Windows launch.

    Success means Windows started the installer, not that installation completed.
    Never use a shell command or silently retry with elevated privileges.
    """
    version = update['version']
    version_tuple(version)
    if update.get('tag') != 'RunDows-v' + version:
        raise UnsafeUpdate('Update tag mismatch')
    installer = Path(installer).absolute()
    if installer.name != f'RunDows-{version}-Setup-x64.exe':
        raise UnsafeUpdate('Unexpected installer filename')
    verify_installer(installer, installer.with_name(f'RunDows-{version}-manifest.json'),
                     installer.with_name(f'RunDows-{version}-manifest.json.sig'),
                     expected_tag=update['tag'])
    if sys.platform != 'win32':
        raise OSError('Kurulum yalnızca Windows üzerinde açılabilir.')
    _launch_windows_installer(installer)

def _launch_windows_installer(installer):
    import ctypes
    from ctypes import wintypes

    class ShellExecuteInfo(ctypes.Structure):
        _fields_ = [('cbSize', wintypes.DWORD), ('fMask', wintypes.ULONG),
                    ('hwnd', wintypes.HWND), ('lpVerb', wintypes.LPCWSTR),
                    ('lpFile', wintypes.LPCWSTR), ('lpParameters', wintypes.LPCWSTR),
                    ('lpDirectory', wintypes.LPCWSTR), ('nShow', ctypes.c_int),
                    ('hInstApp', wintypes.HINSTANCE), ('lpIDList', ctypes.c_void_p),
                    ('lpClass', wintypes.LPCWSTR), ('hkeyClass', wintypes.HKEY),
                    ('dwHotKey', wintypes.DWORD), ('hIcon', wintypes.HANDLE),
                    ('hProcess', wintypes.HANDLE)]

    shell = ctypes.WinDLL('shell32', use_last_error=True)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    ole = ctypes.WinDLL('ole32', use_last_error=True)
    shell.ShellExecuteExW.argtypes = [ctypes.POINTER(ShellExecuteInfo)]
    shell.ShellExecuteExW.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    ole.CoInitializeEx.argtypes = [ctypes.c_void_p, wintypes.DWORD]
    ole.CoInitializeEx.restype = ctypes.c_long
    ole.CoUninitialize.argtypes = []
    ole.CoUninitialize.restype = None
    initialized = ole.CoInitializeEx(None, 0x2 | 0x4)
    # An existing COM apartment (RPC_E_CHANGED_MODE) is also usable.
    if initialized < 0 and initialized != -2147417850:
        raise OSError('Windows kurulum başlatıcısı hazırlanamadı.')
    info = ShellExecuteInfo()
    info.cbSize = ctypes.sizeof(info)
    # NOCLOSEPROCESS | NOASYNC | FLAG_NO_UI. Keep security prompts enabled.
    info.fMask = 0x40 | 0x100 | 0x400
    info.lpVerb = 'open'
    info.lpFile = str(installer)
    info.lpDirectory = str(installer.parent)
    info.nShow = 1
    try:
        if not shell.ShellExecuteExW(ctypes.byref(info)):
            error = ctypes.get_last_error()
            if error == 1223:
                raise InstallerLaunchCancelled('Windows kurulum onayı iptal edildi.')
            raise ctypes.WinError(error)
        if not info.hProcess:
            raise OSError('Windows kurulum işleminin başladığını doğrulayamadı.')
    finally:
        if info.hProcess:
            kernel.CloseHandle(info.hProcess)
        if initialized >= 0:
            ole.CoUninitialize()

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
    names = [f"RunDows-{version}-Setup-x64.exe", f"RunDows-{version}-manifest.json", f"RunDows-{version}-manifest.json.sig"]
    assets = {}
    for asset in release.get("assets", []):
        if asset.get("name") in names:
            if asset["name"] in assets:
                raise UnsafeUpdate("Duplicate asset name")
            url = asset.get("browser_download_url", "")
            parsed = urlparse(url)
            if parsed.scheme != "https" or parsed.hostname != "github.com" or parsed.path != f"/mburakharput/uygulama-guncellemeleri/releases/download/{release['tag_name']}/{asset['name']}":
                raise UnsafeUpdate("Invalid release asset URL")
            assets[asset["name"]] = url
    if set(names) != set(assets):
        raise UnsafeUpdate("Signed update assets missing")
    return {"tag": release["tag_name"], "version": version, "assets": assets}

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
    # Retain verified update in a dedicated temp directory until user opts to open it.
    version = update["version"]
    if not isinstance(version, str):
        raise UnsafeUpdate("Invalid update version")
    version_tuple(version)
    if update.get("tag") != "RunDows-v" + version:
        raise UnsafeUpdate("Update tag mismatch")
    names = (f"RunDows-{version}-Setup-x64.exe",
             f"RunDows-{version}-manifest.json",
             f"RunDows-{version}-manifest.json.sig")
    if not isinstance(update.get("assets"), dict) or set(update["assets"]) != set(names):
        raise UnsafeUpdate("Unexpected update asset filenames")
    # Validate source URLs again at the download boundary, not only during discovery.
    for name in names:
        url = update["assets"][name]
        if not isinstance(url, str):
            raise UnsafeUpdate("Invalid update asset URL")
        parsed = urlparse(url)
        expected_path = ("/mburakharput/uygulama-guncellemeleri/releases/download/"
                         + update["tag"] + "/" + name)
        if (parsed.scheme != "https" or parsed.hostname != "github.com"
                or parsed.port not in (None, 443) or parsed.username is not None
                or parsed.password is not None or parsed.path != expected_path
                or parsed.query or parsed.fragment):
            raise UnsafeUpdate("Invalid update asset URL")
    folder = Path(tempfile.mkdtemp(prefix="RunDows-verified-"))
    try:
        for name in names:
            max_size = MAX_INSTALLER if name.endswith(".exe") else MAX_SIGNATURE if name.endswith(".sig") else MAX_MANIFEST
            _download(update["assets"][name], folder / name, max_size)
        exe = folder / f"RunDows-{update['version']}-Setup-x64.exe"
        manifest = folder / f"RunDows-{update['version']}-manifest.json"
        signature = folder / f"RunDows-{update['version']}-manifest.json.sig"
        verify_installer(exe, manifest, signature, expected_tag=update["tag"])
        return exe
    except Exception:
        import shutil
        shutil.rmtree(folder, ignore_errors=True)
        raise
