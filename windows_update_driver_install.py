"""On-demand Windows Update Agent driver installation with mandatory backup.

No action during discovery. A specific WUA UpdateID and revision must be
confirmed by the UI; the Windows Update Agent validates the delivered package.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

from rundows.services.drivers.devices import device_inventory, export_drivers
from rundows.services.drivers.discovery import match_driver_candidates

GUID = re.compile(r"^[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")

_WUA_INSTALL_SCRIPT = r"""
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$data=ConvertFrom-Json -InputObject $env:RUNDOWS_WUA_REQUEST
$session=New-Object -ComObject Microsoft.Update.Session
$searcher=$session.CreateUpdateSearcher()
$results=$searcher.Search("IsInstalled=0 and IsHidden=0 and Type='Driver'")
$chosen=$null
foreach($u in $results.Updates) {
  if(([string]$u.Identity.UpdateID -ieq [string]$data.update_id) -and
     ([int]$u.Identity.RevisionNumber -eq [int]$data.revision) -and
     ([string]$u.DriverHardwareID -ieq [string]$data.hardware_id)) {
    if($null -ne $chosen) { throw 'Birden fazla sürücü eşleşti.' }
    $chosen=$u
  }
}
if($null -eq $chosen) { throw 'Sürücü adayı Windows Update üzerinde yeniden doğrulanamadı.' }
if($chosen.IsInstalled -or $chosen.IsHidden) { throw 'Sürücü artık yüklenebilir durumda değil.' }
if(-not $chosen.EulaAccepted) { $chosen.AcceptEula() }
$updates=New-Object -ComObject Microsoft.Update.UpdateColl
[void]$updates.Add($chosen)
$download=$session.CreateUpdateDownloader()
$download.Updates=$updates
$downResult=$download.Download()
if(([int]$downResult.ResultCode -ne 2) -or (-not $chosen.IsDownloaded)) {
  throw ('Windows Update indirme başarısız. Sonuç kodu: '+$downResult.ResultCode)
}
$installer=$session.CreateUpdateInstaller()
$installer.Updates=$updates
$installer.ForceQuiet=$true
$installResult=$installer.Install()
$entry=$installResult.GetUpdateResult(0)
@{
  result=[int]$installResult.ResultCode
  item_result=[int]$entry.ResultCode
  hresult=[int64]$entry.HResult
  reboot_required=[bool]$installResult.RebootRequired
  update_id=[string]$chosen.Identity.UpdateID
} | ConvertTo-Json -Compress
"""


def check_update_request(device, candidate):
    """Reject stale/mismatched selections before allowing any system changes."""
    update_id = str(candidate.get("update_id") or "").strip()
    if not GUID.fullmatch(update_id):
        raise ValueError("Windows Update kimliği geçersiz veya eksik.")
    try:
        revision = int(candidate.get("revision"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Windows Update revizyon bilgisi eksik.") from exc
    if revision <= 0:
        raise ValueError("Windows Update revizyonu geçersiz.")
    if not device.get("instance_id"):
        raise ValueError("Aygıt örnek kimliği eksik.")
    matched = match_driver_candidates(device, [candidate])
    if len(matched) != 1 or not matched[0].get("hardware_id"):
        raise ValueError("Sürücü seçili aygıtın donanım kimliğiyle eşleşmiyor.")
    return {"update_id": update_id, "revision": revision,
            "hardware_id": matched[0]["hardware_id"]}


def _run_wua_install(request, timeout=1200):
    env = os.environ.copy()
    env["RUNDOWS_WUA_REQUEST"] = json.dumps(request)
    p = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", _WUA_INSTALL_SCRIPT],
        capture_output=True, text=True, env=env, timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if p.returncode:
        raise OSError("Windows Update indirme/kurulum başarısız: " +
                      (p.stderr or p.stdout or "Bilinmeyen hata").strip()[-800:])
    try:
        data = json.loads(p.stdout.strip())
    except (ValueError, TypeError) as exc:
        raise OSError("Windows Update kurulum sonucu okunamadı.") from exc
    if not isinstance(data, dict) or data.get("update_id", "").casefold() != request["update_id"].casefold():
        raise OSError("Windows Update beklenmeyen sürücü sonucu döndürdü.")
    if data.get("result") != 2 or data.get("item_result") != 2:
        raise OSError("Windows Update kurulumu tamamlamadı. Sonuç: " +
                      str(data.get("item_result")) + ", HRESULT: " + str(data.get("hresult")))
    return data


def install_confirmed_wua_driver(device, candidate, backup_dir):
    """Back up installed drivers and ask Windows Update to install one approved ID.

    This function must only be called after UI approval. No silent installation,
    no unsigned-driver overrides, and no forced reboot.
    """
    if sys.platform != "win32":
        raise OSError("Windows sürücü kurulumu yalnızca Windows üzerinde desteklenir.")
    request = check_update_request(device, candidate)
    connected = device_inventory()
    selected = [d for d in connected if
                str(d.get("instance_id") or "").casefold() ==
                str(device["instance_id"]).casefold()]
    if len(selected) != 1:
        raise ValueError("Aygıt yeniden bulunamadı. Kurulum iptal edildi.")
    check_update_request(selected[0], candidate)

    backup_dir = Path(backup_dir).resolve()
    if backup_dir.exists() and any(backup_dir.iterdir()):
        raise ValueError("Yedek klasörü boş olmalıdır.")
    export_drivers(backup_dir)
    if not backup_dir.exists() or not any(
        p.is_file() and p.suffix.lower() == ".inf" for p in backup_dir.rglob("*.inf")
    ):
        raise OSError("Sürücü yedeği doğrulanamadı; indirme ve kurulum başlatılmadı.")

    result = _run_wua_install(request)
    verification = "Kurulum komutu başarılı; aygıt sürümünün değiştiği ayrıca doğrulanmadı."
    try:
        after = [d for d in device_inventory() if
                 str(d.get("instance_id") or "").casefold() ==
                 str(device["instance_id"]).casefold()]
        if len(after) != 1:
            verification = "Kurulum tamamlandı fakat aygıt son taramada bulunamadı."
        elif after[0].get("problem"):
            verification = "Kurulum tamamlandı fakat aygıt sorun bildirmeye devam ediyor."
    except (OSError, ValueError, subprocess.TimeoutExpired):
        verification = "Kurulum tamamlandı; son aygıt taraması yapılamadı."
    return {"backup": str(backup_dir), "result": result,
            "verification": verification, "reboot_required": bool(result["reboot_required"])}


def install_confirmed_wua_batch(selections, backup_dir, progress=None):
    """Install approved driver offers sequentially after ONE verified backup.

    selections contains (device, candidate) pairs, supplied only after one
    explicit UI confirmation. A reboot requirement stops the remaining queue.
    Failure does not imply rollback of already installed items.
    """
    if sys.platform != "win32":
        raise OSError("Yalnızca Windows üzerinde desteklenir.")
    if not selections or len(selections) > 100:
        raise ValueError("Güncellenecek sürücü sayısı geçersiz.")
    normalized = []
    seen_devices = set()
    seen_updates = set()
    for device, candidate in selections:
        request = check_update_request(device, candidate)
        device_id = str(device["instance_id"]).casefold()
        update_key = (request["update_id"].casefold(), request["revision"])
        if device_id in seen_devices or update_key in seen_updates:
            raise ValueError("Bir aygıt veya sürücü güncellemesi birden fazla seçildi.")
        seen_devices.add(device_id)
        seen_updates.add(update_key)
        normalized.append((dict(device), dict(candidate), request))
    current = device_inventory()
    by_id = {str(d.get("instance_id") or "").casefold(): d for d in current}
    for device, candidate, _ in normalized:
        found = by_id.get(str(device["instance_id"]).casefold())
        if found is None:
            raise ValueError("Seçili aygıtlardan biri bağlantısını kaybetti.")
        check_update_request(found, candidate)

    target = Path(backup_dir).resolve()
    if target.exists() and any(target.iterdir()):
        raise ValueError("Sürücü yedek klasörü boş olmalıdır.")
    if progress:
        progress(0, len(normalized), "Mevcut sürücülerin yedeği alınıyor…")
    export_drivers(target)
    if not target.exists() or not any(
        p.is_file() and p.suffix.lower() == ".inf" for p in target.rglob("*.inf")
    ):
        raise OSError("Yedek doğrulanamadı; hiçbir sürücü indirilmedi veya kurulmadı.")

    results = []
    stopped_for_reboot = False
    for index, (device, candidate, request) in enumerate(normalized, 1):
        if progress:
            progress(index, len(normalized), "İndiriliyor / kuruluyor: " +
                     str(candidate.get("title") or request["update_id"]))
        try:
            present = device_inventory()
            found = [d for d in present if str(d.get("instance_id") or "").casefold()
                     == str(device["instance_id"]).casefold()]
            if len(found) != 1:
                raise ValueError("Aygıt artık bağlı değil.")
            check_update_request(found[0], candidate)
            outcome = _run_wua_install(request)
            reboot = bool(outcome["reboot_required"])
            results.append({"device": device.get("name") or device["instance_id"],
                            "title": candidate.get("title") or "Windows Update sürücüsü",
                            "ok": True, "reboot_required": reboot,
                            "status": "Windows Update kurulumu başarılı; sürüm yeniden doğrulanmalı"})
            if reboot:
                stopped_for_reboot = True
                break
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            results.append({"device": device.get("name") or device["instance_id"],
                            "title": candidate.get("title") or "Windows Update sürücüsü",
                            "ok": False, "reboot_required": False,
                            "status": str(exc)[:350]})
    return {"backup": str(target), "results": results,
            "reboot_required": stopped_for_reboot,
            "pending": len(normalized) - len(results)}
