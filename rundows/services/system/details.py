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

def home_system_summary():
    """Lightweight Windows edition and physical drive overview for dashboard cards."""
    summary = {"windows": f"{platform.system()} {platform.release()}",
               "storage": "Bilgi alınamadı"}
    if sys.platform != "win32":
        return summary
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as key:
            product = str(winreg.QueryValueEx(key, "ProductName")[0])
            build = str(winreg.QueryValueEx(key, "CurrentBuildNumber")[0])
            try:
                display = str(winreg.QueryValueEx(key, "DisplayVersion")[0])
            except OSError:
                display = ""
            # Windows 11 may still identify as Windows 10 in ProductName.
            if build.isdigit() and int(build) >= 22000:
                product = product.replace("Windows 10", "Windows 11")
            summary["windows"] = " · ".join(p for p in (product, display, f"Derleme {build}") if p)
    except (OSError, ValueError, ImportError):
        pass
    script = (
        "$ErrorActionPreference='Stop';"
        "@(Get-PhysicalDisk -ErrorAction Stop |"
        " Select-Object FriendlyName,MediaType,Size) |"
        " ConvertTo-Json -Compress"
    )
    try:
        process = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if process.returncode == 0 and process.stdout.strip():
            disks = json.loads(process.stdout)
            if isinstance(disks, dict):
                disks = [disks]
            descriptions = []
            for disk in disks if isinstance(disks, list) else []:
                if not isinstance(disk, dict):
                    continue
                media = str(disk.get("MediaType") or "").strip()
                if media.casefold() not in ("ssd", "hdd"):
                    media = "Disk"
                try:
                    capacity = f"{int(disk.get('Size')) / 10**9:.0f} GB"
                except (ValueError, TypeError, OverflowError):
                    capacity = "kapasite bilinmiyor"
                descriptions.append(f"{media} · {capacity}")
            if descriptions:
                summary["storage"] = " | ".join(descriptions[:4])
    except (OSError, subprocess.TimeoutExpired, ValueError, TypeError):
        pass
    return summary

def cpu_model_summary(raw):
    """Use explicit Intel model numbers only; avoid speculative generations."""
    import re
    name = str(raw or "").strip()
    match = re.search(r"\b(i[3579])-(\d{4,5})[A-Za-z0-9]*\b", name, re.I)
    if not match:
        return name or "Bilgi alınamadı"
    digits = match.group(2)
    generation = int(digits[:2]) if len(digits) == 5 else int(digits[0])
    if not 1 <= generation <= 20:
        return name
    return f"Intel Core {match.group(1).lower()} · {generation}. nesil · {name}"


def windows_cpu_name(fallback):
    """Read the processor's marketing name without invoking commands."""
    if sys.platform != "win32":
        return fallback
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip() or fallback
    except (OSError, ImportError, ValueError):
        return fallback


def home_drive_summary():
    """List local fixed drive letters with used/total and free space, one per line."""
    if sys.platform != "win32":
        return "Yalnızca Windows"
    try:
        import ctypes
        mask = ctypes.windll.kernel32.GetLogicalDrives()
        lines = []
        for n in range(26):
            if not (mask & (1 << n)):
                continue
            drive = f"{chr(65+n)}:\\"
            if ctypes.windll.kernel32.GetDriveTypeW(drive) != 3:
                continue
            try:
                volume = ctypes.create_unicode_buffer(256)
                label = ""
                try:
                    if ctypes.windll.kernel32.GetVolumeInformationW(
                        drive, volume, len(volume), None, None, None, None, 0
                    ):
                        label = volume.value.strip()
                except (OSError, AttributeError, ValueError):
                    pass
                usage = shutil.disk_usage(drive)
                total = usage.total / (1024**3)
                free = usage.free / (1024**3)
                lines.append(f"{drive[:2]}{(' · '+label) if label else ''} · {total:.1f} GB toplam · {free:.1f} GB boş")
            except OSError:
                lines.append(f"{drive[:2]} · Bilgi alınamadı")
        return "\n".join(lines) if lines else "Yerel sürücü bulunamadı"
    except (OSError, AttributeError, ValueError):
        return "Bilgi alınamadı"
