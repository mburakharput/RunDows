"""Installed-program inventory from the registry, Store/Appx and winget."""

from rundows.services.inventory.registry import installed_program_inventory, registry_inventory_key, uninstall_spec
from rundows.services.inventory.store import (display_installed_name, display_installed_publisher,
                                              filter_installed_inventory, installed_display_sort_key,
                                              installed_source_counts, installed_source_kind,
                                              possible_duplicate_names, protected_appx,
                                              readable_system_package_name)
from rundows.services.inventory.winget import list_installed_packages

__all__ = [
    'installed_program_inventory', 'registry_inventory_key', 'uninstall_spec',
    'display_installed_name', 'display_installed_publisher', 'filter_installed_inventory',
    'installed_display_sort_key', 'installed_source_counts', 'installed_source_kind',
    'possible_duplicate_names', 'protected_appx', 'readable_system_package_name',
    'list_installed_packages',
]
