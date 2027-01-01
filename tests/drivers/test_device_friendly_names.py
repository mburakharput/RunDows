"""PnP device friendly names improve readability without changing device IDs."""
import json
from types import SimpleNamespace
from unittest.mock import patch
from rundows import services


def test_powershell_name_enrichment_preserves_original_instance_id():
    devices=[{'instance_id':r'ACPI\PNP0C0A\0','name':r'ACPI\PNP0C0A\0'}]
    data=[{'InstanceId':r'ACPI\PNP0C0A\0','FriendlyName':'Microsoft ACPI Uyumlu Pil',
           'Class':'Battery','Status':'OK'}]
    result=SimpleNamespace(returncode=0,stdout=json.dumps(data).encode('utf-8'))
    with patch.object(services.shutil,'which',return_value='powershell.exe'), \
         patch.object(services.subprocess,'run',return_value=result):
        enriched=services.enrich_devices_from_powershell(devices)
    assert enriched[0]['name']=='Microsoft ACPI Uyumlu Pil'
    assert enriched[0]['class_name']=='Battery'
    assert enriched[0]['instance_id']==r'ACPI\PNP0C0A\0'


def test_power_shell_failure_leaves_raw_device_records():
    item={'instance_id':'ACPI\\UNKNOWN\\0','name':'ACPI\\UNKNOWN\\0'}
    with patch.object(services.shutil,'which',return_value='powershell.exe'), \
         patch.object(services.subprocess,'run',side_effect=OSError('unavailable')):
        assert services.enrich_devices_from_powershell([item])==[item]


def test_enrichment_does_not_override_existing_good_name():
    item={'instance_id':'DEVICE_1','name':'Existing correct name'}
    result=SimpleNamespace(returncode=0,stdout=json.dumps([{
        'InstanceId':'DEVICE_1','FriendlyName':'Fallback name'}]).encode())
    with patch.object(services.shutil,'which',return_value='powershell.exe'), \
         patch.object(services.subprocess,'run',return_value=result):
        assert services.enrich_devices_from_powershell([item])[0]['name']=='Existing correct name'
