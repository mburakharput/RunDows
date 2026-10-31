"""Read-only, privacy-conscious Windows system inventory."""
import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime

# Explicit allowlist: never collect serial numbers, device IDs, IPs, MACs or usernames.
_FIELDS = {
    "os": ("Caption", "Version", "BuildNumber", "OSArchitecture", "InstallDate", "LastBootUpTime"),
    "cpu": ("Name", "NumberOfCores", "NumberOfLogicalProcessors", "MaxClockSpeed"),
    "memory": ("Capacity", "Speed", "Manufacturer"),
    "gpu": ("Name", "DriverVersion", "AdapterRAM"),
    "board": ("Manufacturer", "Product"),
    "bios": ("Manufacturer", "SMBIOSBIOSVersion", "ReleaseDate"),
    "disks": ("Model", "MediaType", "Size", "InterfaceType"),
    "volumes": ("DeviceID", "Size", "FreeSpace"),
    "network": ("Name", "NetConnectionStatus", "Speed"),
    "tpm": ("TpmPresent", "TpmReady"),
}
_CLASSES = {
    "os": "Win32_OperatingSystem", "cpu": "Win32_Processor",
    "memory": "Win32_PhysicalMemory", "gpu": "Win32_VideoController",
    "board": "Win32_BaseBoard", "bios": "Win32_BIOS",
    "disks": "Win32_DiskDrive", "volumes": "Win32_LogicalDisk",
    "network": "Win32_NetworkAdapter",
}
_LABELS = {
    "os": "Windows", "cpu": "İşlemci", "memory": "Bellek modülleri",
    "gpu": "Ekran kartı", "board": "Anakart", "bios": "BIOS / UEFI",
    "disks": "Fiziksel diskler", "volumes": "Disk bölümleri",
    "network": "Ağ bağdaştırıcıları", "tpm": "TPM",
}


def _powershell_inventory(timeout=18):
    # Fixed queries and fixed property sets; never interpolate user input.
    commands = []
    for key, cls in _CLASSES.items():
        props = ",".join(_FIELDS[key])
        condition = " | Where-Object { $_.NetConnectionStatus -eq 2 }" if key == "network" else ""
        if key == "volumes":
            condition = " | Where-Object { $_.DriveType -eq 3 }"
        commands.append(
            f"try {{ $out.{key} = @(Get-CimInstance -ClassName {cls} -ErrorAction Stop"
            f"{condition} | Select-Object {props}) }}"
            f" catch {{ $out.{key} = @() }}"
        )
    script = (
        "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue';"
        "$out=@{};" + ";".join(commands) +
        ";try { $t=Get-Tpm -ErrorAction Stop;"
        "$out.tpm=@(@{TpmPresent=$t.TpmPresent;TpmReady=$t.TpmReady}) }"
        " catch { $out.tpm=@() };"
        "$out | ConvertTo-Json -Depth 6 -Compress"
    )
    completed = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, text=True, timeout=timeout,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if completed.returncode:
        raise OSError("Windows sistem sorgusu tamamlanamadı.")
    return json.loads(completed.stdout)


def detailed_system_report():
    """Gather safe public system properties, with graceful fallback."""
    result = {
        "collected_at": datetime.now().astimezone().isoformat(),
        "platform": platform.system(),
        "architecture": platform.machine(),
        "winget": "Hazır" if shutil.which("winget") else "Bulunamadı",
        "sections": {},
    }
    if sys.platform != "win32":
        result["notice"] = "Ayrıntılı donanım sorgusu yalnızca Windows üzerinde desteklenir."
        return result
    try:
        raw = _powershell_inventory()
    except (OSError, subprocess.TimeoutExpired, ValueError, json.JSONDecodeError):
        result["notice"] = "Windows sorgusu başarısız veya zaman aşımına uğradı."
        return result
    for key, names in _FIELDS.items():
        records = raw.get(key) or []
        if isinstance(records, dict):
            records = [records]
        safe = []
        for entry in records if isinstance(records, list) else []:
            if isinstance(entry, dict):
                safe.append({name: entry.get(name) for name in names if entry.get(name) is not None})
        result["sections"][_LABELS[key]] = safe
    return result


def formatted_system_report(report):
    lines = ["RunDows · Ayrıntılı Sistem Bilgileri", ""]
    lines.append(f"Kontrol zamanı: {report.get('collected_at','—')}")
    lines.append(f"Platform: {report.get('platform','—')} · {report.get('architecture','—')}")
    lines.append(f"Winget: {report.get('winget','—')}")
    if report.get("notice"):
        lines.append(report["notice"])
    for heading, items in report.get("sections", {}).items():
        lines.extend(("", heading))
        if not items:
            lines.append("  Bilgi alınamadı.")
        for i, item in enumerate(items, 1):
            if len(items) > 1:
                lines.append(f"  #{i}")
            for name, value in item.items():
                lines.append(f"  {name}: {value}")
    return "\n".join(lines)
