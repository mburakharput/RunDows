"""Read-only Windows Update Agent driver candidate discovery.

WUA search does not download or install anything. Each candidate is retained
only when DriverHardwareID exactly matches one of the selected device IDs.
"""

import json
import re
import subprocess
import sys

from rundows.services.drivers.devices import device_inventory
from rundows.services.drivers.oem import (match_oem_recommendations,
                                          official_coverage_status,
                                          scan_oem_driver_updates)


def match_driver_candidates(device, candidates):
    raw = device.get("hardware_ids") or []
    ids = raw if isinstance(raw, (list, tuple)) else re.split(r"[\r\n;,]+", str(raw))
    ids = {str(item).strip().casefold() for item in ids if str(item).strip()}
    matches = []
    for update in candidates:
        if not isinstance(update, dict):
            continue
        hardware = str(update.get("hardware_id") or "").strip()
        if hardware and hardware.casefold() in ids:
            matches.append({
                "title": str(update.get("title") or "Windows sürücü güncellemesi"),
                "hardware_id": hardware,
                "manufacturer": str(update.get("manufacturer") or "—"),
                "version": str(update.get("version") or "—"),
                "source": "Windows Update",
                "update_id": str(update.get("update_id") or ""),
                "revision": update.get("revision"),
            })
    return matches


def windows_update_driver_candidates(device, timeout=100):
    """Scan WUA metadata in an isolated PowerShell child process; no installation."""
    if sys.platform != "win32":
        raise OSError("Windows Update yalnızca Windows üzerinde kullanılabilir.")
    script = (
        "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';"
        "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);"
        "$session=New-Object -ComObject Microsoft.Update.Session;"
        "$searcher=$session.CreateUpdateSearcher();"
        "$results=$searcher.Search(\"IsInstalled=0 and IsHidden=0 and Type='Driver'\");"
        "$items=@();"
        "foreach($u in $results.Updates){"
        "try{ $items+=@{title=[string]$u.Title;"
        "hardware_id=[string]$u.DriverHardwareID;"
        "manufacturer=[string]$u.DriverManufacturer;"
        "version=[string]$u.DriverVersion;"
        "update_id=[string]$u.Identity.UpdateID;"
        "revision=[int]$u.Identity.RevisionNumber} }catch{} };"
        "ConvertTo-Json -InputObject @($items) -Depth 4 -Compress"
    )
    p = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if p.returncode:
        raise OSError("Windows Update sürücü sorgusu başarısız: " +
                      (p.stderr or p.stdout or "Bilinmeyen hata").strip()[-350:])
    try:
        raw = json.loads(p.stdout.lstrip("\ufeff"))
    except (ValueError, TypeError) as exc:
        raise OSError("Windows Update sonuçları okunamadı.") from exc
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list):
        raise OSError("Windows Update yanıtı beklenen biçimde değil.")
    return match_driver_candidates(device, raw)


def windows_update_all_driver_candidates():
    """Read connected hardware once and query Windows Update exactly once.

    Do not mark devices without a Windows Update offer as up to date: OEM
    support channels can have other suitable drivers.
    """
    devices = device_inventory()
    versions = installed_driver_versions()
    for device in devices:
        device["driver_version"] = (versions.get(str(device.get("instance_id") or "").casefold())
                                    or str(device.get("driver_version") or ""))
    all_ids = []
    for device in devices:
        raw = device.get("hardware_ids") or []
        values = raw if isinstance(raw, (list, tuple)) else re.split(r"[\r\n;,]+", str(raw))
        all_ids.extend(str(value).strip() for value in values if str(value).strip())
    candidates = windows_update_driver_candidates({"hardware_ids": all_ids}) if all_ids else []
    oem = scan_oem_driver_updates()
    oem_matches = match_oem_recommendations(devices, oem.get("recommendations") or [])
    rows = []
    for device in devices:
        matched = match_driver_candidates(device, candidates)
        if matched:
            for candidate in matched:
                rows.append({"device": dict(device), "candidate": dict(candidate),
                             "status": "Windows Update adayı"})
        else:
            rows.append({"device": dict(device), "candidate": None,
                         "status": "Windows Update'te aday yok · üreticiyi kontrol edin"})
    return {"devices": len(devices), "candidates": len([r for r in rows if r["candidate"]]),
            "rows": rows, "oem": oem, "oem_matches": oem_matches,
            "sources": official_coverage_status()}


def installed_driver_versions():
    """Read installed PnP driver versions using a single read-only CIM query."""
    if sys.platform != "win32":
        return {}
    script = (
        "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);"
        "Get-CimInstance Win32_PnPSignedDriver | "
        "Select-Object DeviceID,DriverVersion | ConvertTo-Json -Compress -Depth 3"
    )
    try:
        p = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, timeout=70,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if p.returncode:
            return {}
        payload = json.loads(p.stdout.decode("utf-8-sig"))
        rows = [payload] if isinstance(payload, dict) else payload
        if not isinstance(rows, list):
            return {}
        return {str(item["DeviceID"]).casefold(): str(item.get("DriverVersion") or "")
                for item in rows if isinstance(item, dict) and item.get("DeviceID")}
    except (OSError, ValueError, UnicodeError, subprocess.TimeoutExpired):
        return {}
