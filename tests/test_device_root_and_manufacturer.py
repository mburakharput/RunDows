"""Synthetic Windows root node and device manufacturer display checks."""
import json
from types import SimpleNamespace
from unittest.mock import patch
from rundows import services

def test_htree_root_has_descriptive_label_without_changing_id():
    device={'name':r'HTREE\ROOT\0','instance_id':r'HTREE\ROOT\0'}
    assert services.display_device_name(device)=='Windows donanım ağacı (kök düğüm)'
    assert device['instance_id']==r'HTREE\ROOT\0'

def test_existing_pnp_metadata_can_supply_manufacturer():
    device={'instance_id':'DEVICE_1','name':'Aygıt'}
    result=SimpleNamespace(returncode=0,stdout=json.dumps([{
        'InstanceId':'DEVICE_1','FriendlyName':'Aygıt','Manufacturer':'Üretici A',
        'Class':'System','Status':'OK'}]).encode('utf-8'))
    with patch.object(services.shutil,'which',return_value='powershell.exe'), \
         patch.object(services.subprocess,'run',return_value=result):
        record=services.enrich_devices_from_powershell([device])[0]
    assert record['manufacturer']=='Üretici A'
    assert record['instance_id']=='DEVICE_1'

def test_existing_manufacturer_not_overwritten():
    device={'instance_id':'DEVICE_1','name':'Aygıt','manufacturer':'Önceki üretici'}
    result=SimpleNamespace(returncode=0,stdout=json.dumps([{
        'InstanceId':'DEVICE_1','Manufacturer':'Başka üretici'}]).encode('utf-8'))
    with patch.object(services.shutil,'which',return_value='powershell.exe'), \
         patch.object(services.subprocess,'run',return_value=result):
        record=services.enrich_devices_from_powershell([device])[0]
    assert record['manufacturer']=='Önceki üretici'


def test_scan_uses_single_bulk_query_without_per_device_property_lookup():
    source=__import__('pathlib').Path(__file__).resolve().parents[1].joinpath('rundows/services/drivers/devices.py').read_text(encoding='utf-8')
    block=source.split('def enrich_devices_from_powershell(devices):',1)[1].split('def device_inventory():',1)[0]
    assert 'Get-PnpDevice | Select-Object' in block
    assert 'Get-PnpDeviceProperty' not in block
