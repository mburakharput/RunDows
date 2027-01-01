"""Tests for TTL cache, parallel catalog scanning, startup inspector, and HKCU tweaks."""
import io
import time
from pathlib import Path

from rundows.services.drivers.catalog import search_catalog_for_devices
from rundows.services.system.startup import list_startup_entries
from rundows.services.system.tweaks import SAFE_TWEAKS
from rundows.utils.cache import invalidate_cache, read_cache, write_cache

ROOT = Path(__file__).resolve().parents[2]


def test_ttl_cache_write_read_expire_invalidate(tmp_path):
    assert read_cache('missing', cache_dir=tmp_path) is None
    assert write_cache('upgrades', {'count': 3}, cache_dir=tmp_path, now=100.0) is True
    assert read_cache('upgrades', max_age_seconds=60.0, cache_dir=tmp_path, now=120.0) == {'count': 3}
    # Expired
    assert read_cache('upgrades', max_age_seconds=60.0, cache_dir=tmp_path, now=200.0) is None
    # Clock moved backwards -> invalid
    assert read_cache('upgrades', max_age_seconds=60.0, cache_dir=tmp_path, now=50.0) is None
    # Invalidate
    assert invalidate_cache('upgrades', cache_dir=tmp_path) is True
    assert read_cache('upgrades', max_age_seconds=60.0, cache_dir=tmp_path, now=120.0) is None


def test_parallel_catalog_search_handles_multiple_devices():
    html = (
        '<table id="ctl00_catalogBody_updateMatches">'
        '<tr id="11111111-2222-3333-4444-555555555555_R0">'
        '<td><input type="checkbox"/></td>'
        '<td><a id="11111111-2222-3333-4444-555555555555_link">Vendor Driver 1.2.3.4</a></td>'
        '<td>Windows 11</td><td>Drivers</td><td>1/1/2026</td><td>1.2.3.4</td><td>10 MB</td>'
        '</tr></table>'
    ).encode('utf-8')

    class FakeResponse(io.BytesIO):
        def __init__(self, data, url):
            super().__init__(data)
            self._url = url
        def geturl(self): return self._url
        def __enter__(self): return self
        def __exit__(self, *args): return False

    def fake_opener(req, timeout=15):
        time.sleep(0.01)
        return FakeResponse(html, req.full_url)

    devices = [
        {'name': f'Dev {i}', 'instance_id': f'PCI\\VEN_8086&DEV_000{i}',
         'hardware_ids': f'PCI\\VEN_8086&DEV_000{i}', 'class_name': 'Display',
         'driver_version': '1.0.0.0'}
        for i in range(6)
    ]
    result = search_catalog_for_devices(devices, max_devices=6, max_workers=3, opener=fake_opener)
    assert result['scanned'] == 6
    assert result['found'] == 6
    assert result['newer'] == 6
    assert result['errors'] == []


def test_startup_entries_returns_structured_list():
    entries = list_startup_entries()
    assert isinstance(entries, list)
    for entry in entries:
        assert {'name', 'command', 'location', 'source'} <= set(entry)


def test_safe_tweaks_are_all_hkcu_compatible():
    assert len(SAFE_TWEAKS) >= 4
    ids = [t['id'] for t in SAFE_TWEAKS]
    assert len(ids) == len(set(ids))
    for tweak in SAFE_TWEAKS:
        assert tweak['kind'] in ('dword', 'key_presence')
        assert tweak['key'].startswith('SOFTWARE\\')


def test_main_wires_maintenance_dialog():
    source = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'Başlangıç & Hızlı Ayarlar' in source
    assert 'def open_maintenance_dialog(self):' in source
    assert 'MaintenanceDialog' in source
