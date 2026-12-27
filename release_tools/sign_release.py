"""RunDows Ed25519 offline signing: private seed never leaves this PC.

Requires: py -m pip install pynacl
Usage:
  py release_tools/sign_release.py keygen --key-file "C:/.../release.key"
  py release_tools/sign_release.py public --key-file "C:/.../release.key"
  py release_tools/sign_release.py sign --key-file "C:/.../release.key" --installer "RunDows-0.9.28-Setup-x64.exe"
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
from nacl.signing import SigningKey, VerifyKey
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rundows.updater.verification import safe_installer_name

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "release-config.json"

def load_key(path):
    raw = Path(path).read_text(encoding="ascii").strip()
    seed = bytes.fromhex(raw)
    if len(seed) != 32:
        raise ValueError("Expected a 32-byte Ed25519 seed")
    return SigningKey(seed)

def ensure_outside_repo(path):
    p = Path(path).resolve()
    if p.is_relative_to(ROOT.resolve()):
        raise ValueError("Private key must be outside the source repository")
    return p

def public_key(keyfile):
    return load_key(keyfile).verify_key.encode().hex()

def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in ("keygen", "public", "sign", "verify"):
        p = sub.add_parser(cmd)
        p.add_argument("--key-file", required=(cmd != "verify"))
        if cmd in ("sign", "verify"):
            p.add_argument("--installer", required=True)
    args = parser.parse_args()
    path = ensure_outside_repo(args.key_file) if args.key_file else None
    if args.command == "keygen":
        path.parent.mkdir(parents=True, exist_ok=True)
        seed = os.urandom(32)
        # 'x' refuses to overwrite any existing private key
        with path.open("x", encoding="ascii") as stream:
            stream.write(seed.hex() + "\n")
        if os.name == "nt":
            import subprocess
            import getpass
            account = os.environ.get("USERDOMAIN", "") + "\\" + getpass.getuser()
            subprocess.run(["icacls", str(path), "/inheritance:r", "/grant:r", f"{account}:(R)"], check=True, capture_output=True)
        print("PUBLIC_KEY=" + public_key(path))
        return
    if args.command == "public":
        print("PUBLIC_KEY=" + public_key(path))
        return
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    key = load_key(path) if args.command == "sign" else None
    if not cfg.get("signing_public_key"):
        raise ValueError("release-config.json signing_public_key has not been configured")
    if key is not None and key.verify_key.encode().hex() != cfg["signing_public_key"]:
        raise ValueError("Private key does not match RunDows trusted public key")
    installer = Path(args.installer)
    version = cfg["version"]
    expected = safe_installer_name(installer.name)
    if not installer.is_file():
        raise ValueError("Installer file not found")
    digest = hashlib.sha256()
    size = 0
    with installer.open('rb') as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b''):
            size += len(chunk)
            digest.update(chunk)
    manifest = {
        "schema": 1, "app": "RunDows", "version": version,
        "tag": "RunDows-v" + version, "name": expected,
        "size": size, "sha256": digest.hexdigest(),
    }
    payload = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("ascii")
    target = installer.with_name(f"RunDows-{version}-manifest.json")
    sig_path = target.with_name(target.name + ".sig")
    if args.command == "sign":
        signature = key.sign(payload).signature
        VerifyKey(bytes.fromhex(cfg["signing_public_key"])).verify(payload, signature)
        target.write_bytes(payload)
        sig_path.write_text(signature.hex() + "\n", encoding="ascii")
        print("SIGNED_AND_VERIFIED: " + str(target))
    else:
        actual_manifest = target.read_bytes()
        if actual_manifest != payload:
            raise ValueError("Manifest does not match installer or trusted configuration")
        signature = bytes.fromhex(sig_path.read_text(encoding="ascii").strip())
        VerifyKey(bytes.fromhex(cfg["signing_public_key"])).verify(actual_manifest, signature)
        print("SIGNATURE_VALID: " + str(target))

if __name__ == "__main__":
    main()
