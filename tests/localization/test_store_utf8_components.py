"""Microsoft component display and Windows PowerShell UTF-8 regression tests."""
from pathlib import Path
from rundows.services import display_installed_name, readable_system_package_name

CODE=(Path(__file__).resolve().parents[2]/'rundows/services/inventory/registry.py').read_text(encoding='utf-8')

def test_known_microsoft_component_gets_readable_component_label():
    item={'name':'Microsoft.Windows.CloudExperienceHost','source':'Microsoft Store / Appx'}
    assert display_installed_name(item)=='Windows bileşeni · Cloud Experience Host'
    assert item['name']=='Microsoft.Windows.CloudExperienceHost'

def test_guid_package_is_not_given_guessed_name():
    value='1527c705-839a-4832-9118-54d48d6a0c89'
    assert readable_system_package_name(value)==value

def test_windows_provided_turkish_name_has_priority():
    item={'name':'Microsoft.Windows.Example','source':'Microsoft Store / Appx',
          'display_name':'Örnek Görüntüleyici'}
    assert display_installed_name(item)=='Örnek Görüntüleyici'

def test_powershell_console_output_is_utf8():
    assert '[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)' in CODE
    assert "'$OutputEncoding=[Console]::OutputEncoding; '" in CODE
