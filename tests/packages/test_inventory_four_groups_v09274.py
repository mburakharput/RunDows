import pytest
from rundows.services import installed_source_counts, filter_installed_inventory, uninstall_spec

SAMPLES=[
    {'name':'Windows component','source':'Windows kayıtları','system':True},
    {'name':'Store app','source':'Microsoft Store / Appx','package_full_name':'Sample_2.1.0.0_x64__abcdefghijk'},
    {'name':'Desktop app','source':'Windows kayıtları','uninstall_string':'msiexec.exe /X {12345678-1234-1234-1234-123456789ABC}'},
]

def test_separate_groups():
    assert installed_source_counts(SAMPLES)=={'all':3,'system':1,'store':1,'desktop':1}
    for key,expected in [('system','Windows component'),('store','Store app'),('desktop','Desktop app')]:
        assert [x['name'] for x in filter_installed_inventory(SAMPLES,key)]==[expected]

def test_system_uninstall_blocked():
    with pytest.raises(ValueError):uninstall_spec(SAMPLES[0])

def test_store_uninstaller_requires_full_id():
    assert uninstall_spec(SAMPLES[1])[0]=='powershell.exe'
    with pytest.raises(ValueError):uninstall_spec({'source':'Microsoft Store / Appx'})

def test_desktop_uninstall_uses_no_shell():
    assert uninstall_spec(SAMPLES[2])[:2]==['msiexec.exe','/X']
