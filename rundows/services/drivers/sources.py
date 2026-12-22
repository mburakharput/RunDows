"""Official driver discovery links, no downloads or installations."""

from urllib.parse import quote
import re

OFFICIAL_SUPPORT = {
    'dell': ('Dell Destek', 'https://www.dell.com/support/home/'),
    'lenovo': ('Lenovo Destek', 'https://pcsupport.lenovo.com/'),
    'hp': ('HP Destek', 'https://support.hp.com/'),
    'hewlett': ('HP Destek', 'https://support.hp.com/'),
    'asus': ('ASUS Destek', 'https://www.asus.com/support/'),
    'acer': ('Acer Destek', 'https://www.acer.com/support/'),
    'msi': ('MSI Destek', 'https://www.msi.com/support'),
    'intel': ('Intel Destek', 'https://www.intel.com/content/www/us/en/support.html'),
    'amd': ('AMD Destek', 'https://www.amd.com/en/support'),
    'nvidia': ('NVIDIA Sürücüler', 'https://www.nvidia.com/Download/index.aspx'),
    'realtek': ('Realtek', 'https://www.realtek.com/'),
    'samsung': ('Samsung Destek', 'https://www.samsung.com/support/'),
    'gigabyte': ('GIGABYTE Destek', 'https://www.gigabyte.com/Support'),
    'qualcomm': ('Qualcomm Destek', 'https://www.qualcomm.com/support'),
    'microsoft': ('Microsoft Destek', 'https://support.microsoft.com/windows'),
}
CATALOG_URL = 'https://www.catalog.update.microsoft.com/Search.aspx?q='
WINDOWS_UPDATE_URI = 'ms-settings:windowsupdate'


def suitable_hardware_id(device):
    """Take a hardware identifier, not arbitrary untrusted text or a device description."""
    value = device.get('hardware_ids') or ''
    if isinstance(value, (list, tuple)):
        ids = [str(v) for v in value]
    else:
        ids = re.split(r'[\r\n;,]+', str(value))
    ids = [v.strip().strip("[]'\" ") for v in ids]
    for value in ids:
        if re.fullmatch(r'[A-Za-z0-9_&\\+.#-]{4,160}', value) and ('VEN_' in value.upper() or 'VID_' in value.upper()):
            return value
    return None


def catalog_search_url(device):
    hardware = suitable_hardware_id(device)
    return CATALOG_URL + quote(hardware, safe='') if hardware else None


def manufacturer_support(device):
    manufacturer = (device.get('manufacturer') or '').casefold()
    for key, result in OFFICIAL_SUPPORT.items():
        if key in manufacturer:
            return result
    return None


KNOWN_PCI_VENDOR = {
    "8086": "intel",
    "10DE": "nvidia",
    "1002": "amd",
    "1022": "amd",
    "10EC": "realtek",
}


def official_source_for_device(device):
    """Find an official support entry, never claim that a new driver exists."""
    matched = manufacturer_support(device)
    if matched:
        return {"name": matched[0], "url": matched[1], "status": "Üreticide kontrol edilmeli"}
    ids = device.get("hardware_ids") or []
    values = ids if isinstance(ids, (list, tuple)) else re.split(r"[\r\n;,]+", str(ids))
    for value in values:
        match = re.search(r"(?i)PCI\\VEN_([0-9A-F]{4})&DEV_[0-9A-F]{4}", str(value))
        if not match:
            continue
        brand = KNOWN_PCI_VENDOR.get(match.group(1).upper())
        if brand and brand in OFFICIAL_SUPPORT:
            name, url = OFFICIAL_SUPPORT[brand]
            return {"name": name, "url": url, "status": "Üreticide kontrol edilmeli"}
    return {"name": "Kaynak belirlenemedi", "url": None,
            "status": "Resmî kaynak elle araştırılmalı"}
