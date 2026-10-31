"""RunDows update asset verifier. Fail closed: never execute an installer here."""
import hashlib
import json
from pathlib import Path

from nacl.exceptions import BadSignatureError
from nacl.signing import VerifyKey

PUBLIC_KEY = bytes.fromhex("3caba05bf5756fda0b8bc2ffe7b23c8087521dcfda67ce465d45cc6fd371c008")
APP = "RunDows"
TAG_PREFIX = "RunDows-v"


class UnsafeUpdate(ValueError):
    """The supplied update must not be trusted or installed."""


def verify_installer(installer, manifest_file, signature_file, expected_tag=None):
    """Verify Ed25519 signature AND installer bytes. Returns authenticated metadata.

    Caller must download all three assets from the same release and must not
    launch the installer if this function raises an exception.
    """
    installer = Path(installer)
    manifest_file = Path(manifest_file)
    signature_file = Path(signature_file)
    try:
        raw_manifest = manifest_file.read_bytes()
        signature = bytes.fromhex(signature_file.read_text(encoding="ascii").strip())
        if len(signature) != 64:
            raise UnsafeUpdate("Invalid Ed25519 signature length")
        VerifyKey(PUBLIC_KEY).verify(raw_manifest, signature)
        manifest = json.loads(raw_manifest.decode("utf-8"))
        if not isinstance(manifest, dict) or manifest.get("schema") != 1:
            raise UnsafeUpdate("Unsupported manifest schema")
        version = manifest.get("version")
        if not isinstance(version, str) or not version or not all(
            part.isascii() and part.isdigit() for part in version.split(".")
        ) or len(version.split(".")) not in (3, 4):
            raise UnsafeUpdate("Invalid release version")
        if (manifest.get("app") != APP or
                manifest.get("tag") != TAG_PREFIX + version or
                manifest.get("name") != f"RunDows-{version}-Setup-x64.exe"):
            raise UnsafeUpdate("Manifest belongs to another release")
        if expected_tag is not None and manifest["tag"] != expected_tag:
            raise UnsafeUpdate("Release tag mismatch")
        if installer.name != manifest["name"]:
            raise UnsafeUpdate("Installer filename mismatch")
        if type(manifest.get("size")) is not int or installer.stat().st_size != manifest["size"]:
            raise UnsafeUpdate("Installer size mismatch")
        expected_hash = manifest.get("sha256")
        if not isinstance(expected_hash, str) or len(expected_hash) != 64:
            raise UnsafeUpdate("Missing installer checksum")
        digest = hashlib.sha256()
        with installer.open("rb") as source:
            for block in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(block)
        if digest.hexdigest() != expected_hash.lower():
            raise UnsafeUpdate("Installer checksum mismatch")
        return manifest
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, BadSignatureError) as exc:
        raise UnsafeUpdate(f"Update verification failed: {exc}") from exc
