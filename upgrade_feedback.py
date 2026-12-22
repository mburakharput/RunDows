"""Presentation-only parsing of winget upgrade output.

Never interpret stage estimates as measured download progress.
"""
import re

STAGES = {
    "download": "İndiriliyor",
    "verify": "Dosya doğrulanıyor",
    "install": "Kuruluyor",
    "complete": "Tamamlandı",
    "failure": "Başarısız",
}

def upgrade_event(line):
    """Return (kind, readable message) for meaningful output; None for noise."""
    text = str(line or "").strip()
    lower = text.casefold()
    if not text or text.startswith("> winget"):
        return None
    if "1618" in lower and ("exit code" in lower or "kod " in lower or "installer failed" in lower):
        return ("failure", "Kurulum bekliyor: Windows Installer üzerinde başka bir kurulum çalışıyor (1618). Mevcut kurulumun bitmesini bekleyip yeniden deneyin.")
    if "another installation is already in progress" in lower:
        return ("failure", "Windows Installer meşgul. Başka bir kurulumun tamamlanması bekleniyor.")
    if "successfully verified installer hash" in lower:
        return ("verify", "İndirilen paketin bütünlüğü doğrulandı.")
    if "starting package install" in lower or "starting installer" in lower:
        return ("install", "Kurulum başlatıldı.")
    if "successfully installed" in lower:
        return ("complete", "Paket başarıyla güncellendi.")
    if lower.startswith("downloading ") or lower.startswith("indiriliyor "):
        return ("download", "Paket indiriliyor.")
    if "installer failed" in lower or lower.startswith("başarısız:"):
        return ("failure", "Paket güncellenemedi. Hata bilgisi teknik günlükte.")
    return None


def format_upgrade_event(kind, message, package=None):
    prefix = f"{package} · " if package else ""
    return f"{prefix}{message}"


def visible_download_progress(line):
    """Read an actual percent only when winget explicitly reports a transfer ratio.

    Ordinary '19%' installer stage text must not be presented as download %.
    """
    text = str(line or "")
    if not re.search(r"\b(?:download(?:ing)?|indir(?:me|iliyor))\b", text, re.I):
        return None
    match = re.search(r"(?<!\d)(100|[1-9]?\d)(?:[.,]\d+)?\s*%", text)
    return int(match.group(1)) if match else None
