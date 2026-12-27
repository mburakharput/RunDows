"""Store app display names are read from Windows, not guessed from package IDs."""
from pathlib import Path
from rundows.services import display_installed_name, uninstall_spec
import pytest

CODE=(Path(__file__).resolve().parents[1]/'rundows/services/inventory/registry.py').read_text(encoding='utf-8')


def test_native_start_menu_friendly_name_preferred():
    record={'name':'SomePublisher.AppPackage','source':'Microsoft Store / Appx',
            'display_name':'My Actual App','package_full_name':'SomePublisher.AppPackage_1.0_x64'}
    assert display_installed_name(record)=='My Actual App'
    assert record['name']=='SomePublisher.AppPackage'


def test_unknown_store_app_keeps_original_name_if_no_native_display_name():
    record={'name':'unrecognized.package.id','source':'Microsoft Store / Appx','display_name':''}
    assert display_installed_name(record)=='unrecognized.package.id'


def test_power_shell_joins_by_package_family_not_display_name():
    assert 'Get-StartApps' in CODE
    assert 'PackageFamilyName' in CODE
    assert 'DisplayName=$friendly' in CODE
    assert '$names.Count -eq 1' in CODE


def test_display_name_cannot_change_uninstall_target():
    record={'name':'MyPackage','source':'Microsoft Store / Appx','display_name':'Friendly Name',
            'package_full_name':'MyPackage_1.0_x64','system':False}
    assert display_installed_name(record)=='Friendly Name'
    assert uninstall_spec(record)[-1].endswith('MyPackage_1.0_x64')
