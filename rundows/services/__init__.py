"""RunDows service layer: packages, inventory, drivers, backup, profiles, system."""

import sys
import shutil
import subprocess

from rundows.services.backup import (inspect_backup, list_backups, restore_backup,
                                     safe_backup, select_safe_paths)
from rundows.services.drivers import (device_inventory, device_type_label,
                                      driver_inventory, export_drivers,
                                      parse_pnp_devices, display_device_name,
                                      decode_windows_tool_output,
                                      enrich_devices_from_powershell)
from rundows.services.events import load_events, save_event
from rundows.services.inventory import (filter_installed_inventory,
                                        installed_program_inventory,
                                        installed_source_counts, installed_source_kind,
                                        list_installed_packages,
                                        possible_duplicate_names, protected_appx,
                                        readable_system_package_name,
                                        registry_inventory_key, uninstall_spec,
                                        display_installed_name,
                                        display_installed_publisher,
                                        installed_display_sort_key)
from rundows.services.profiles import list_profiles, read_profile, write_profile
from rundows.services.system import system_report
from rundows.core.constants import PKG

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
    'PKG', 'enrich_devices_from_powershell',
]
