"""RunDows update asset verifier. Fail closed: never execute an installer here."""
import hashlib
import json
import re
from pathlib import Path

from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

PUBLIC_KEY = bytes.fromhex("3caba05bf5756fda0b8bc2ffe7b23c8087521dcfda67ce465d45cc6fd371c008")
APP = "RunDows"
TAG_PREFIX = "RunDows-v"


class UnsafeUpdate(ValueError):
    """The supplied update must not be trusted or installed."""


# One plain Windows basename: never an absolute path, directory, URL or traversal.
SAFE_SETUP_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._ -]*\.exe\Z", re.ASCII | re.IGNORECASE)


def safe_installer_name(name):
    if (not isinstance(name, str) or len(name) > 180 or ".." in name
            or not SAFE_SETUP_NAME.fullmatch(name) or name.rstrip(" .") != name
            or name.split(".", 1)[0].upper() in {"CON", "PRN", "AUX", "NUL"}
            or re.fullmatch(r"(?:COM|LPT)[1-9]", name.split(".", 1)[0], re.I)):
        raise UnsafeUpdate("Unsafe installer filename")
    return name


def verify_manifest(manifest_file, signature_file, expected_tag=None, expected_version=None):
    """Authenticate the exact manifest bytes before trusting its name or metadata."""
    try:
        raw_manifest = Path(manifest_file).read_bytes()
        signature = bytes.fromhex(Path(signature_file).read_text(encoding="ascii").strip())
        if len(signature) != 64:
            raise UnsafeUpdate("Invalid Ed25519 signature length")
        VerifyKey(PUBLIC_KEY).verify(raw_manifest, signature)
        manifest = json.loads(raw_manifest.decode("utf-8"))
        if not isinstance(manifest, dict) or type(manifest.get("schema")) is not int or manifest["schema"] != 1:
            raise UnsafeUpdate("Unsupported manifest schema")
        version = manifest.get("version")
        if (not isinstance(version, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2,3}", version)):
            raise UnsafeUpdate("Invalid release version")
        if (manifest.get("app") != APP or manifest.get("tag") != TAG_PREFIX + version):
            raise UnsafeUpdate("Manifest belongs to another release")
        if expected_tag is not None and manifest["tag"] != expected_tag:
            raise UnsafeUpdate("Release tag mismatch")
        if expected_version is not None and version != expected_version:
            raise UnsafeUpdate("Release version mismatch")
        safe_installer_name(manifest.get("name"))
        size = manifest.get("size")
        if type(size) is not int or not 0 < size <= 1024 * 1024 * 1024:
            raise UnsafeUpdate("Invalid installer size")
        digest = manifest.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            raise UnsafeUpdate("Invalid installer checksum")
        return manifest
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, BadSignatureError) as exc:
        raise UnsafeUpdate(f"Update verification failed: {exc}") from exc


def verify_installer(installer, manifest_file, signature_file, expected_tag=None):
    """Recheck signed metadata and downloaded installer bytes before execution."""
    manifest = verify_manifest(manifest_file, signature_file, expected_tag=expected_tag)
    installer = Path(installer)
    try:
        if installer.name != manifest["name"]:
            raise UnsafeUpdate("Installer filename mismatch")
        if installer.stat().st_size != manifest["size"]:
            raise UnsafeUpdate("Installer size mismatch")
        digest = hashlib.sha256()
        with installer.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != manifest["sha256"].lower():
            raise UnsafeUpdate("Installer checksum mismatch")
        return manifest
    except (OSError, ValueError) as exc:
        raise UnsafeUpdate(f"Update verification failed: {exc}") from exc
