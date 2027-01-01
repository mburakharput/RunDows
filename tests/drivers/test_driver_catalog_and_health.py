"""Tests for WHQL Microsoft Update Catalog scanner, driver health, and OEM detection."""
import io
from datetime import date
from pathlib import Path

from rundows.services.drivers.catalog import (
    compare_driver_versions,
    fetch_catalog_candidates,
    parse_catalog_html,
    parse_driver_version,
    search_catalog_for_devices,
    select_priority_devices,
)
from rundows.services.drivers.health import (
    assess_device_driver_health,
    parse_driver_date,
    summarize_driver_health,
)
from rundows.services.drivers.oem import detect_installed_vendor_tools, official_coverage_status

ROOT = Path(__file__).resolve().parents[2]

SAMPLE_CATALOG_HTML = """
<html><body>
<table id="ctl00_catalogBody_updateMatches">
  <tr id="11111111-2222-3333-4444-555555555555_R0">
    <td><input type="checkbox" /></td>
    <td><a id="11111111-2222-3333-4444-555555555555_link">Intel Corporation - Display - 31.0.101.5590</a></td>
    <td>Windows 11</td>
    <td>Drivers (Display)</td>
    <td>5/12/2026</td>
    <td>31.0.101.5590</td>
    <td>640.2 MB</td>
  </tr>
  <tr id="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee_R0">
    <td><input type="checkbox" /></td>
    <td><a id="aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee_link">Security Update for Windows</a></td>
    <td>Windows 11</td>
    <td>Security Updates</td>
    <td>5/12/2026</td>
    <td>n/a</td>
    <td>12.0 MB</td>
  </tr>
</table>
</body></html>
"""


def test_parse_catalog_html_filters_to_drivers_and_builds_scoped_url():
    items = parse_catalog_html(SAMPLE_CATALOG_HTML)
    assert len(items) == 1
    row = items[0]
    assert row['version'] == '31.0.101.5590'
    assert row['update_id'] == '11111111-2222-3333-4444-555555555555'
    assert row['detail_url'] == (
        'https://www.catalog.update.microsoft.com/ScopedViewInline.aspx'
        '?updateid=11111111-2222-3333-4444-555555555555'
    )


def test_compare_driver_versions():
    assert parse_driver_version('31.0.101.5590') == (31, 0, 101, 5590)
    assert compare_driver_versions('31.0.101.4000', '31.0.101.5590') == 'newer'
    assert compare_driver_versions('31.0.101.5590', '31.0.101.5590') == 'same'
    assert compare_driver_versions('32.0.101.1000', '31.0.101.5590') == 'older'
    assert compare_driver_versions('—', '31.0.101.5590') == 'unknown'


def test_fetch_and_search_catalog_for_devices():
    class FakeResponse(io.BytesIO):
        def __init__(self, data, url):
            super().__init__(data)
            self._url = url
        def geturl(self): return self._url
        def __enter__(self): return self
        def __exit__(self, *args): return False

    def fake_opener(req, timeout=15):
        return FakeResponse(SAMPLE_CATALOG_HTML.encode('utf-8'), req.full_url)

    device = {
        'name': 'Intel Graphics',
        'instance_id': r'PCI\VEN_8086&DEV_9A49',
        'hardware_ids': r'PCI\VEN_8086&DEV_9A49',
        'class_name': 'Display',
        'driver_version': '31.0.101.4000',
    }
    found = fetch_catalog_candidates(device, opener=fake_opener)
    assert len(found) == 1
    assert found[0]['version_status'] == 'newer'

    bulk = search_catalog_for_devices([device], opener=fake_opener)
    assert bulk['scanned'] == 1
    assert bulk['found'] == 1
    assert bulk['newer'] == 1
    assert bulk['errors'] == []


def test_driver_health_assessment_and_priority_sorting():
    today = date(2027, 1, 1)
    assert parse_driver_date('15.03.2022') == date(2022, 3, 15)
    assert parse_driver_date('2025-11-01') == date(2025, 11, 1)
    assert parse_driver_date('05/20/2023') == date(2023, 5, 20)

    devices = [
        {'name': 'Healthy Net', 'class_name': 'Net', 'driver': 'oem1.inf', 'driver_date': '2026-10-01'},
        {'name': 'Old Audio', 'class_name': 'MEDIA', 'driver': 'oem2.inf', 'driver_date': '2021-01-01'},
        {'name': 'Microsoft Basic Display Adapter', 'class_name': 'Display', 'driver': '', 'driver_date': '2020-01-01'},
        {'name': 'Broken USB', 'class_name': 'USB', 'problem': 'Code 28', 'driver': ''},
    ]
    summary = summarize_driver_health(devices, today=today)
    assert summary['counts']['critical'] == 1
    assert summary['counts']['attention'] == 1
    assert summary['counts']['aged'] == 1
    assert summary['counts']['ok'] == 1
    assert summary['items'][0]['device']['name'] == 'Broken USB'
    assert assess_device_driver_health(devices[2], today=today)['level'] == 'attention'


def test_select_priority_devices_orders_problems_first():
    devices = [
        {'name': 'Other', 'class_name': 'System', 'hardware_ids': r'PCI\VEN_8086&DEV_0001'},
        {'name': 'GPU', 'class_name': 'Display', 'hardware_ids': r'PCI\VEN_10DE&DEV_2684'},
        {'name': 'Broken', 'class_name': 'USB', 'problem': 'Code 10', 'hardware_ids': r'USB\VID_1234&PID_5678'},
    ]
    ordered = select_priority_devices(devices, max_devices=2)
    assert [d['name'] for d in ordered] == ['Broken', 'GPU']


def test_official_coverage_and_vendor_tool_detection():
    status = official_coverage_status()
    assert 'Microsoft Update Catalog' in status
    assert 'Lenovo' in status
    assert isinstance(detect_installed_vendor_tools(program_files=[]), list)


def test_main_wires_driver_audit_dialog():
    source = (ROOT / 'main.py').read_text(encoding='utf-8')
    assert 'Sürücü Sağlık & Katalog' in source
    assert 'def open_driver_audit(self):' in source
    assert 'DriverAuditDialog' in source
