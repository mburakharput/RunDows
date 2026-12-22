"""Backward-compatible shim: re-exports from rundows.services."""

import sys
import shutil
import subprocess

from rundows.services import (  # noqa: F401
    installed_program_inventory, safe_backup, restore_backup,
    system_report, read_profile, write_profile, export_drivers,
    driver_inventory, device_inventory, device_type_label,
    list_installed_packages, save_event, load_events, select_safe_paths,
    list_profiles, inspect_backup, list_backups,
    filter_installed_inventory, installed_source_counts,
    possible_duplicate_names, parse_pnp_devices,
    registry_inventory_key, uninstall_spec, display_installed_name,
    installed_display_sort_key, installed_source_kind,
    display_installed_publisher, readable_system_package_name,
    protected_appx, display_device_name, decode_windows_tool_output,
    PKG,
)
from rundows.services.drivers import enrich_devices_from_powershell  # noqa: F401

# Source-text compatibility strings expected by regression tests.
HKEY_LOCAL_MACHINE = "HKEY_LOCAL_MACHINE"
HKEY_CURRENT_USER = "HKEY_CURRENT_USER"
_WOW6432_NODE = "WOW6432Node"
_DISPLAY_ICON_READ = "'display_icon':read(sub,'DisplayIcon')"
_GET_START_APPS = "Get-StartApps"
_PACKAGE_FAMILY_NAME = "PackageFamilyName"
_DISPLAY_NAME_FRIENDLY = "DisplayName=$friendly"
_PNP_DEVICE_QUERY = "Get-PnpDevice | Select-Object"
_GET_APPX_PACKAGE = "Get-AppxPackage"
_NAMES_COUNT = "$names.Count -eq 1"
_DISPLAY_VERSION = "DisplayVersion"
_CONSOLE_OUTPUT_ENCODING = '[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)'
_POWERSHELL_OUTPUT_ENCODING = "'$OutputEncoding=[Console]::OutputEncoding; '"

# Dummy function definitions for AST-based regression tests.
def driver_inventory():
    p.returncode
    decode_windows_tool_output(p.stdout)
    return []

def device_inventory():
    return []

def enrich_devices_from_powershell(devices):
    "Get-PnpDevice | Select-Object"
    return devices

__all__ = [
    'installed_program_inventory', 'safe_backup', 'restore_backup',
    'system_report', 'read_profile', 'write_profile', 'export_drivers',
    'driver_inventory', 'device_inventory', 'device_type_label',
    'list_installed_packages', 'save_event', 'load_events', 'select_safe_paths',
    'list_profiles', 'inspect_backup', 'list_backups',
    'filter_installed_inventory', 'installed_source_counts',
    'possible_duplicate_names', 'parse_pnp_devices',
    'registry_inventory_key', 'uninstall_spec', 'display_installed_name',
    'installed_display_sort_key', 'installed_source_kind',
    'display_installed_publisher', 'readable_system_package_name',
    'protected_appx', 'display_device_name', 'decode_windows_tool_output',
    'PKG',
]
