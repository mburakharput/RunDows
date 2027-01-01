"""Conservative local INF update workflow.

Discovery is through official Windows Update/manufacturer links; it is not proof of
availability. Only verified catalog-signed, hardware-matched local INF packages
can proceed to an explicit backup-and-install transaction.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

from rundows.services.drivers.backup import inspect_inf, install_matched_inf, match_connected_hardware
from rundows.services.drivers.devices import device_inventory, export_drivers


def parse_inf_catalog_names(text):
    """Read only CatalogFile directives from the INF [Version] section.

    Split on lines rather than using a multiline expression that can swallow
    the next section or treat a missing CAT as a valid signature.
    """
    in_version = False
    names = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            in_version = line[1:-1].strip().casefold() == "version"
            continue
        if not in_version or "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key.strip().casefold() != "catalogfile" and not key.strip().casefold().startswith("catalogfile."):
            continue
        value = value.split(";", 1)[0].strip().strip('"')
        if value:
            names.append(value)
    return names


def inspect_candidate(inf, device, signature_checker=None):
    """Preflight one selected device and one local INF, without installing."""
    inf_path = Path(inf)
    if inf_path.is_symlink():
        raise ValueError("Sembolik bağlantı üzerinden sürücü kurulumu engellendi.")
    inf = inf_path.resolve(strict=True)
    if sys.platform != "win32":
        raise OSError("Yalnızca Windows üzerinde desteklenir.")
    if inf.suffix.casefold() != ".inf":
        raise ValueError("Yalnızca gerçek INF dosyaları kabul edilir.")
    record = inspect_inf(inf, inf.parent)
    values = device.get("hardware_ids") or []
    device_ids = values if isinstance(values, (list, tuple)) else re.split(
        r"[\r\n;,]+", str(values)
    )
    device_ids = [str(value).strip().upper() for value in device_ids]
    instance_id = str(device.get("instance_id") or "").upper()
    hardware = [
        value for value in record["hardware_ids"]
        if any(identifier == value or identifier.startswith(value + "&")
               for identifier in device_ids if identifier)
        or instance_id == value or instance_id.startswith(value + "&")
    ]
    if not hardware:
        raise ValueError("INF donanım kimliği seçili aygıtla eşleşmiyor.")
    raw = inf.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = raw.decode("utf-16", errors="replace")
    else:
        text = raw.decode("utf-8-sig", errors="replace")
        if text.count("\ufffd") > 15:
            text = raw.decode("cp1252", errors="replace")
    catalog_names = parse_inf_catalog_names(text)
    allowed_names = {name.strip().strip('"').casefold() for name in catalog_names
                     if name.strip().strip('"').casefold().endswith(".cat")
                     and Path(name.strip().strip('"')).name == name.strip().strip('"')}
    catalogs = sorted(p for p in inf.parent.iterdir()
                      if p.is_file() and not p.is_symlink() and
                      p.name.casefold() in allowed_names)
    if not catalogs:
        raise ValueError("INF tarafından belirtilen CAT kataloğu bulunamadı.")
    checker = signature_checker or verify_catalog_signature
    verified = [str(p) for p in catalogs if checker(p)]
    if not verified:
        raise ValueError("CAT dijital imzası doğrulanamadı. Kurulum engellendi.")
    return {"inf": str(inf), "root": str(inf.parent),
            "device_id": str(device.get("instance_id") or ""),
            "matches": hardware, "verified_catalogs": verified}


def verify_catalog_signature(cat):
    """Require PowerShell Authenticode status=Valid; no bypass or trust changes."""
    script = "$s=Get-AuthenticodeSignature -LiteralPath $env:RUNDOWS_CAT_PATH; $s.Status.ToString()"
    env = os.environ.copy()
    env["RUNDOWS_CAT_PATH"] = str(cat)
    p = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        env=env, capture_output=True, text=True, timeout=25,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return p.returncode == 0 and p.stdout.strip() == "Valid"


def backup_then_install(candidate, backup_dir):
    """Revalidate current hardware and catalog after consent; backup must succeed."""
    if sys.platform != "win32":
        raise OSError("Yalnızca Windows üzerinde desteklenir.")
    inf = Path(candidate["inf"]).resolve(strict=True)
    current = device_inventory()
    selected = [d for d in current if str(d.get("instance_id", "")).casefold()
                == candidate["device_id"].casefold()]
    if len(selected) != 1 or not candidate["device_id"]:
        raise ValueError("Seçili aygıt yeniden doğrulanamadı; kurulum engellendi.")
    again = inspect_candidate(inf, selected[0])
    if set(again["matches"]) != set(candidate["matches"]):
        raise ValueError("Donanım kimliği değişti; kurulum engellendi.")
    backup_dir = Path(backup_dir).resolve()
    if backup_dir.exists() and any(backup_dir.iterdir()):
        raise ValueError("Yedek hedefi boş olmalı.")
    export_drivers(backup_dir)
    if not any(p.is_file() and p.suffix.lower() == ".inf" for p in backup_dir.rglob("*.inf")):
        raise OSError("Sürücü yedeği doğrulanamadı. Kurulum başlatılmadı.")
    output = install_matched_inf(inf, inf.parent, again["matches"], selected)
    verification = "Aygıt yeniden taranamadı; kurulan sürümü Windows Aygıt Yöneticisi üzerinden doğrulayın."
    try:
        inspected = device_inventory()
        matching = [d for d in inspected if str(d.get("instance_id") or "").casefold()
                    == candidate["device_id"].casefold()]
        if len(matching) == 1:
            checked = matching[0]
            if checked.get("problem"):
                verification = "Aygıt hâlâ sorun bildiriyor; sürücü sürümünü ve aygıt durumunu inceleyin."
            else:
                verification = ("Aygıt yeniden taramada bulundu. Yeni sürücü sürümü henüz "
                                "bağımsız olarak doğrulanmadı.")
        else:
            verification = "Aygıt yeniden taramada bulunamadı; donanım durumunu kontrol edin."
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return {"backup": str(backup_dir), "result": output, "verification": verification}
