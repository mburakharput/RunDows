"""Read-only Microsoft Update Catalog WHQL driver search & version comparison.

Fetches only official HTTPS Microsoft Update Catalog search pages and parses
the results table with stdlib html.parser. Never downloads or installs binaries.
"""
from __future__ import annotations

import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from html.parser import HTMLParser
from urllib.parse import urlparse

from rundows import APP_VERSION
from rundows.services.drivers.sources import CATALOG_URL, suitable_hardware_id

SCOPED_VIEW_URL = 'https://www.catalog.update.microsoft.com/ScopedViewInline.aspx?updateid='
MAX_CATALOG_HTML = 1_500_000
_GUID_RE = re.compile(r'^[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$')
_VERSION_RE = re.compile(r'\b(\d+\.\d+\.\d+(?:\.\d+)?)\b')
_PRIORITY_CLASSES = frozenset({
    'display', 'net', 'media', 'sound', 'audioendpoint', 'bluetooth',
    'diskdrive', 'hdc', 'scsiadapter', 'camera', 'printer', 'securitydevices',
})


def parse_driver_version(value: str | None) -> tuple[int, ...] | None:
    """Parse a 3- or 4-part numeric driver version into an integer tuple."""
    match = _VERSION_RE.search(str(value or ''))
    if not match:
        return None
    parts = tuple(int(p) for p in match.group(1).split('.'))
    return parts + (0,) * (4 - len(parts))


def compare_driver_versions(installed: str | None, candidate: str | None) -> str:
    """Compare installed vs candidate driver version honestly.

    Returns one of: 'newer', 'same', 'older', 'unknown'.
    """
    cur = parse_driver_version(installed)
    new = parse_driver_version(candidate)
    if cur is None or new is None:
        return 'unknown'
    if new > cur:
        return 'newer'
    if new < cur:
        return 'older'
    return 'same'


class _CatalogTableParser(HTMLParser):
    """Extract rows from the Microsoft Update Catalog #ctl00_catalogBody_updateMatches table."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.in_table = False
        self.table_depth = 0
        self.in_row = False
        self.in_cell = False
        self.current_row_id = ''
        self.current_link_id = ''
        self.current_cells: list[str] = []
        self.current_text: list[str] = []
        self.rows: list[dict] = []

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        if tag == 'table':
            if attr.get('id') == 'ctl00_catalogBody_updateMatches':
                self.in_table = True
                self.table_depth = 1
            elif self.in_table:
                self.table_depth += 1
        elif self.in_table and tag == 'tr':
            self.in_row = True
            self.current_row_id = str(attr.get('id') or '')
            self.current_link_id = ''
            self.current_cells = []
        elif self.in_row and tag == 'td':
            self.in_cell = True
            self.current_text = []
        elif self.in_cell and tag == 'a':
            aid = str(attr.get('id') or '')
            if '_link' in aid:
                self.current_link_id = aid

    def handle_data(self, data):
        if self.in_cell:
            self.current_text.append(data)

    def handle_endtag(self, tag):
        if tag == 'td' and self.in_cell:
            text = re.sub(r'\s+', ' ', ''.join(self.current_text)).strip()
            self.current_cells.append(text)
            self.in_cell = False
        elif tag == 'tr' and self.in_row:
            self.in_row = False
            if len(self.current_cells) >= 6:
                candidate_id = ''
                if self.current_link_id:
                    candidate_id = self.current_link_id.split('_link', 1)[0]
                elif '_' in self.current_row_id:
                    candidate_id = self.current_row_id.split('_', 1)[0]
                self.rows.append({
                    'update_id': candidate_id if _GUID_RE.fullmatch(candidate_id) else '',
                    'cells': list(self.current_cells),
                })
        elif tag == 'table' and self.in_table:
            self.table_depth -= 1
            if self.table_depth <= 0:
                self.in_table = False


def parse_catalog_html(html: str, *, drivers_only: bool = True, limit: int = 25) -> list[dict]:
    """Parse Microsoft Update Catalog search HTML into bounded driver candidate dicts."""
    parser = _CatalogTableParser()
    parser.feed(str(html or '')[:MAX_CATALOG_HTML])
    results: list[dict] = []
    for raw in parser.rows:
        cells = raw['cells']
        # Standard columns: [checkbox, title, products, classification, last_updated, version, size]
        if len(cells) >= 7:
            title, products, classification, last_updated, version, size = cells[1:7]
        else:
            title, products, classification, last_updated, size = cells[1:6]
            version = ''
        if not title:
            continue
        cls_low = classification.casefold()
        if drivers_only and 'driver' not in cls_low and 'sürücü' not in cls_low:
            continue
        if not version or not parse_driver_version(version):
            match = _VERSION_RE.search(title)
            if match:
                version = match.group(1)
        update_id = raw['update_id']
        detail_url = (SCOPED_VIEW_URL + update_id) if update_id else ''
        results.append({
            'title': title[:200],
            'products': products[:160],
            'classification': classification[:80],
            'last_updated': last_updated[:40],
            'version': (version or '—')[:40],
            'size': size[:40],
            'update_id': update_id,
            'detail_url': detail_url,
            'source': 'Microsoft Update Catalog',
        })
        if len(results) >= limit:
            break
    return results


def fetch_catalog_candidates(device: dict, *, timeout: int = 15, opener=None, limit: int = 10) -> list[dict]:
    """Query Microsoft Update Catalog over HTTPS for one device's validated hardware ID."""
    url = ''
    from rundows.services.drivers.sources import catalog_search_url
    url = catalog_search_url(device) or ''
    if not url:
        return []
    parsed = urlparse(url)
    if parsed.scheme != 'https' or parsed.hostname != 'www.catalog.update.microsoft.com':
        raise ValueError('Geçersiz Microsoft Update Catalog adresi.')
    req = urllib.request.Request(
        url,
        headers={
            'User-Agent': f'RunDows/{APP_VERSION} (read-only driver catalog lookup)',
            'Accept': 'text/html',
        },
    )
    opener = opener or urllib.request.urlopen
    with opener(req, timeout=timeout) as response:
        final = urlparse(response.geturl())
        if final.scheme != 'https' or final.hostname != 'www.catalog.update.microsoft.com':
            raise ValueError('Beklenmeyen katalog yönlendirmesi.')
        raw = response.read(MAX_CATALOG_HTML + 1)
    if len(raw) > MAX_CATALOG_HTML:
        raise ValueError('Katalog yanıtı güvenlik boyut sınırını aşıyor.')
    html = raw.decode('utf-8', errors='replace')
    installed_ver = device.get('driver_version') or ''
    candidates = parse_catalog_html(html, drivers_only=True, limit=limit)
    for item in candidates:
        item['version_status'] = compare_driver_versions(installed_ver, item.get('version'))
        item['installed_version'] = installed_ver or '—'
        item['hardware_id'] = suitable_hardware_id(device) or ''
    return candidates


def select_priority_devices(devices: list[dict], *, max_devices: int = 12) -> list[dict]:
    """Choose the most relevant hardware-ID devices for bounded catalog scanning."""
    def sort_key(dev: dict):
        cls = str(dev.get('class_name') or '').strip().casefold()
        has_problem = bool(dev.get('problem'))
        important_class = cls in _PRIORITY_CLASSES
        return (not has_problem, not important_class, str(dev.get('name') or '').casefold())

    eligible = [d for d in devices if suitable_hardware_id(d)]
    eligible.sort(key=sort_key)
    return eligible[:max(1, min(max_devices, 30))]


def search_catalog_for_devices(
    devices: list[dict],
    *,
    max_devices: int = 12,
    max_workers: int = 4,
    timeout: int = 15,
    opener=None,
) -> dict:
    """Scan Microsoft Update Catalog in parallel for prioritized devices (read-only)."""
    targets = select_priority_devices(devices, max_devices=max_devices)
    rows: list[dict] = []
    errors: list[str] = []
    if not targets:
        return {'scanned': 0, 'found': 0, 'newer': 0, 'rows': rows, 'errors': errors}

    workers = max(1, min(int(max_workers), 6, len(targets)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        future_map = {
            pool.submit(fetch_catalog_candidates, device, timeout=timeout, opener=opener, limit=5): device
            for device in targets
        }
        for future in as_completed(future_map):
            device = future_map[future]
            try:
                found = future.result()
                for candidate in found:
                    rows.append({'device': dict(device), 'candidate': candidate})
            except (OSError, ValueError) as exc:
                errors.append(f"{device.get('name') or device.get('instance_id')}: {str(exc)[:100]}")

    newer = sum(1 for r in rows if r['candidate'].get('version_status') == 'newer')
    return {
        'scanned': len(targets),
        'found': len(rows),
        'newer': newer,
        'rows': rows,
        'errors': errors,
    }
