"""Safe optional OEM driver discovery: read-only tools already installed.

No automatic tool download, update installation or firmware flashing. OEM scan
runs only for the current PC manufacturer, using supported read-only CLI modes.
"""

import os
import subprocess
import sys
import tempfile
from pathlib import Path
import xml.etree.ElementTree as ET


def _system_manufacturer():
    if sys.platform != "win32":
        return ""
    cmd = ("(Get-CimInstance Win32_ComputerSystem).Manufacturer")
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd],
            capture_output=True, text=True, timeout=25,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return result.stdout.strip() if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _oem_executable(manufacturer, program_files=None):
    """Allow only known OEM tool locations in Program Files, not PATH or temp."""
    if sys.platform != "win32":
        return None
    folders = program_files if program_files is not None else [
        os.environ.get("ProgramFiles", r"C:\Program Files"),
        os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
    ]
    manufacturer = manufacturer.casefold()
    paths = []
    if "dell" in manufacturer:
        paths = [
            Path("Dell") / "CommandUpdate" / "dcu-cli.exe",
            Path("Dell") / "Update" / "dcu-cli.exe",
        ]
    elif "hp" in manufacturer or "hewlett" in manufacturer:
        paths = [Path("HP") / "HP Image Assistant" / "HPImageAssistant.exe"]
    for folder in folders:
        if not folder:
            continue
        for candidate in paths:
            root = Path(folder)
            executable = root / candidate
            if executable.is_file() and not executable.is_symlink():
                try:
                    if executable.resolve().is_relative_to(root.resolve()):
                        return executable
                except (OSError, ValueError):
                    continue
    return None


def parse_oem_recommendations(folder):
    """Extract only recognizable recommendation entries from bounded OEM XML reports."""
    found = []
    for path in Path(folder).rglob("*.xml"):
        if len(found) >= 50:
            break
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 2_000_000:
            continue
        try:
            root = ET.parse(path).getroot()
        except (ET.ParseError, OSError, ValueError):
            continue
        for item in root.iter():
            name = item.tag.rsplit("}", 1)[-1].lower()
            if name not in ("update", "recommendation", "softpaq", "package"):
                continue
            fields = {child.tag.rsplit("}", 1)[-1].lower():
                      str(child.text or "").strip()
                      for child in item if len(child) == 0 and child.text}
            title = next((fields[key] for key in
                          ("name", "title", "description", "softpaqname")
                          if fields.get(key)), None)
            version = next((fields[key] for key in
                            ("version", "driverversion", "releaseversion")
                            if fields.get(key)), None)
            if title:
                hardware_id = next((fields[key] for key in
                                    ("hardwareid", "hardware_id", "pnpid", "deviceid")
                                    if fields.get(key)), None)
                found.append({"title": title[:180], "version": (version or "Belirtilmedi")[:65],
                              "hardware_id": (hardware_id or "")[:160],
                              "status": "OEM önerisi · indirme/kurulum doğrulaması gerekli"})
            if len(found) >= 50:
                break
    return found


def match_oem_recommendations(devices, recommendations):
    """Only explicit OEM hardware IDs may be linked to a concrete device."""
    import re
    device_by_id = {}
    for device in devices:
        raw = device.get("hardware_ids") or []
        identifiers = raw if isinstance(raw, (list, tuple)) else re.split(r"[\r\n;,]+", str(raw))
        for identifier in identifiers:
            value = str(identifier).strip().casefold()
            if value:
                device_by_id.setdefault(value, []).append(device)
    matched = []
    unmatched = []
    for recommendation in recommendations:
        explicit = str(recommendation.get("hardware_id") or "").strip()
        candidates = device_by_id.get(explicit.casefold(), []) if explicit else []
        if len(candidates) == 1:
            matched.append({"device": dict(candidates[0]), "recommendation": dict(recommendation),
                            "verified": False, "status": "OEM kimlik eşleşmesi · kurulum ayrıca doğrulanmalı"})
        else:
            unmatched.append(dict(recommendation))
    return {"matched": matched, "unmatched": unmatched}


def scan_oem_driver_updates(manufacturer=None):
    """Scan official installed OEM utility without any install action."""
    if sys.platform != "win32":
        return {"status": "unavailable", "summary": "Yalnızca Windows", "source": None}
    manufacturer = manufacturer if manufacturer is not None else _system_manufacturer()
    manufacturer = manufacturer.strip()
    if not manufacturer:
        return {"status": "unavailable", "summary": "Bilgisayar üreticisi belirlenemedi", "source": None}
    low = manufacturer.casefold()
    vendor = "Dell" if "dell" in low else ("HP" if "hp" in low or "hewlett" in low else None)
    if not vendor:
        return {"status": "unsupported", "summary": manufacturer +
                " için güvenilir otomatik OEM sorgulayıcı henüz mevcut değil",
                "source": manufacturer}
    executable = _oem_executable(manufacturer)
    if executable is None:
        return {"status": "not_installed", "summary": vendor +
                " resmî analiz aracı yüklü değil; OEM taraması yapılmadı",
                "source": vendor}
    with tempfile.TemporaryDirectory(prefix="rundows-oem-scan-") as folder:
        report = Path(folder)
        if vendor == "Dell":
            args = [str(executable), "/scan", "-updateType=driver", "-silent",
                    "-report=" + str(report / "driver-report.xml")]
        else:
            args = [str(executable), "/Operation:Analyze", "/Category:Drivers",
                    "/Selection:All", "/Action:List", "/Silent",
                    "/ReportFolder:" + str(report)]
        try:
            result = subprocess.run(
                args, capture_output=True, text=True, timeout=240,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            return {"status": "error", "summary": vendor + " sürücü taraması başarısız: " +
                    str(exc)[:180], "source": vendor}
        files = [p.name for p in report.rglob("*") if p.is_file()]
        suggestions = parse_oem_recommendations(report)
        if result.returncode != 0:
            return {"status": "review", "summary": vendor + " taraması sonuç kodu: " +
                    str(result.returncode) + " · ayrıntılar üretici uygulamasında kontrol edilmeli",
                    "source": vendor, "reports": files[:10]}
        return {"status": "scanned", "summary": vendor +
                " sürücü analizi tamamlandı; rapor ayrıntıları doğrulanmadan "
                "güncelleme bulunduğu iddia edilmez",
                "source": vendor, "reports": files[:10], "recommendations": suggestions}


def detect_installed_vendor_tools(program_files=None):
    """Read-only detection of known official OEM/GPU driver utilities in Program Files."""
    if sys.platform != "win32":
        return []
    folders = program_files if program_files is not None else [
        os.environ.get("ProgramFiles", r"C:\Program Files"),
        os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
    ]
    specs = [
        ("Dell", "Dell Command | Update", [
            Path("Dell") / "CommandUpdate" / "dcu-cli.exe",
            Path("Dell") / "Update" / "dcu-cli.exe",
        ]),
        ("HP", "HP Image Assistant", [
            Path("HP") / "HP Image Assistant" / "HPImageAssistant.exe",
        ]),
        ("Lenovo", "Lenovo System Update", [
            Path("Lenovo") / "System Update" / "tvsu.exe",
            Path("Lenovo") / "ThinInstaller" / "ThinInstaller.exe",
        ]),
        ("Intel", "Intel Driver & Support Assistant", [
            Path("Intel") / "Driver and Support Assistant" / "DSAService.exe",
        ]),
        ("AMD", "AMD Software: Adrenalin Edition", [
            Path("AMD") / "CNext" / "CNext" / "RadeonSoftware.exe",
        ]),
        ("NVIDIA", "NVIDIA App / GeForce Experience", [
            Path("NVIDIA Corporation") / "NVIDIA App" / "CEF" / "NVIDIA App.exe",
            Path("NVIDIA Corporation") / "NVIDIA GeForce Experience" / "NVIDIA GeForce Experience.exe",
        ]),
    ]
    found = []
    for vendor, label, rel_paths in specs:
        matched_path = None
        for folder in folders:
            if not folder:
                continue
            root = Path(folder)
            for rel in rel_paths:
                candidate = root / rel
                try:
                    if (candidate.is_file() and not candidate.is_symlink()
                            and candidate.resolve().is_relative_to(root.resolve())):
                        matched_path = str(candidate)
                        break
                except (OSError, ValueError):
                    continue
            if matched_path:
                break
        if matched_path:
            found.append({"vendor": vendor, "name": label, "path": matched_path})
    return found


def official_coverage_status():
    """Coverage matrix for sources not exposing trustworthy public discovery."""
    return {
        "Windows Update": "otomatik sorgulama",
        "Microsoft Update Catalog": "salt okunur WHQL HTML taraması; doğrulanmış resmî katalog API'si yok",
        "Intel": "resmî Intel DSA tespiti / destek sayfası",
        "AMD": "resmî AMD Software tespiti / destek sayfası",
        "NVIDIA": "resmî NVIDIA yazılım tespiti / destek sayfası",
        "Dell / HP": "desteklenen ve bilgisayarda kurulu OEM aracıyla salt okunur sorgu",
        "Lenovo": "Lenovo System Update / ThinInstaller varlık tespiti ve destek bağlantısı",
        "Diğer üreticiler": "resmî destek sayfasından doğrulama gerekli",
    }
