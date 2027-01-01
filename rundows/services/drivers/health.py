"""Read-only driver health & age analyzer for prioritizing updates."""
from __future__ import annotations

import re
from datetime import date, datetime

_IMPORTANT_CLASSES = frozenset({
    'display', 'net', 'media', 'sound', 'audioendpoint', 'bluetooth',
    'diskdrive', 'hdc', 'scsiadapter', 'camera', 'printer',
})
_GENERIC_HINTS = ('microsoft basic', 'generic', 'genel', 'standard', 'vga')
_DATE_RE = re.compile(r'(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})|(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})')


def parse_driver_date(value: str | None) -> date | None:
    """Parse common Windows driver dates (YYYY-MM-DD, MM/DD/YYYY, DD.MM.YYYY)."""
    text = str(value or '').strip()
    if not text:
        return None
    match = _DATE_RE.search(text)
    if not match:
        return None
    try:
        if match.group(1):
            return date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        a, b, year = int(match.group(4)), int(match.group(5)), int(match.group(6))
        # Prefer DD.MM.YYYY when dot-separated or a > 12; otherwise try MM/DD/YYYY.
        if '.' in text or a > 12:
            return date(year, b, a)
        return date(year, a, b)
    except ValueError:
        return None


def assess_device_driver_health(device: dict, *, today: date | None = None) -> dict:
    """Classify one device's driver health without making speculative update claims."""
    today = today or date.today()
    reasons: list[str] = []
    level = 'ok'
    priority = 3

    if device.get('problem'):
        reasons.append(f"Sorun bildiriliyor ({device['problem']})")
        level = 'critical'
        priority = 0

    cls = str(device.get('class_name') or '').strip().casefold()
    name = str(device.get('name') or '').casefold()
    driver = str(device.get('driver') or '').strip()
    if cls in _IMPORTANT_CLASSES and (not driver or any(hint in name for hint in _GENERIC_HINTS)):
        reasons.append('Genel veya eksik sürücü')
        if priority > 1:
            level = 'attention'
            priority = 1

    drv_date = parse_driver_date(device.get('driver_date'))
    age_days: int | None = None
    if drv_date is not None and drv_date <= today:
        age_days = (today - drv_date).days
        if age_days >= 1095:  # 3+ years
            reasons.append(f'Eski tarih ({age_days // 365} yıl)')
            if priority > 2:
                level = 'aged'
                priority = 2
        elif age_days >= 540:  # 18+ months
            reasons.append('18+ ay önce yayımlanmış')
            if priority > 2:
                level = 'review'
                priority = 2

    return {
        'level': level,
        'priority': priority,
        'reasons': reasons,
        'age_days': age_days,
    }


def summarize_driver_health(devices: list[dict], *, today: date | None = None) -> dict:
    """Analyze and sort connected devices by driver health priority."""
    counts = {'total': len(devices), 'critical': 0, 'attention': 0, 'aged': 0, 'review': 0, 'ok': 0}
    assessed: list[dict] = []
    for device in devices:
        health = assess_device_driver_health(device, today=today)
        counts[health['level']] = counts.get(health['level'], 0) + 1
        assessed.append({'device': dict(device), 'health': health})
    assessed.sort(key=lambda row: (row['health']['priority'], str(row['device'].get('name') or '').casefold()))
    return {'counts': counts, 'items': assessed}
