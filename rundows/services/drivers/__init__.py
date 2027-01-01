"""Driver discovery, backup and update services."""

from rundows.services.drivers.backup import (install_matched_inf, inspect_inf,
                                             list_backup_infs, match_connected_hardware,
                                             signature_status)
from rundows.services.drivers.devices import (DEVICE_CLASS_LABELS, device_inventory,
                                              device_type_label, display_device_name,
                                              driver_inventory, enrich_devices_from_powershell,
                                              export_drivers, parse_pnp_devices,
                                              decode_windows_tool_output)
from rundows.services.drivers.discovery import (installed_driver_versions,
                                                match_driver_candidates,
                                                windows_update_all_driver_candidates,
                                                windows_update_driver_candidates)
from rundows.services.drivers.catalog import (compare_driver_versions,
                                              fetch_catalog_candidates,
                                              parse_catalog_html,
                                              parse_driver_version,
                                              search_catalog_for_devices,
                                              select_priority_devices)
from rundows.services.drivers.health import (assess_device_driver_health,
                                             parse_driver_date,
                                             summarize_driver_health)
from rundows.services.drivers.oem import (detect_installed_vendor_tools,
                                          match_oem_recommendations,
                                          official_coverage_status,
                                          scan_oem_driver_updates)
from rundows.services.drivers.sources import (CATALOG_URL, OFFICIAL_SUPPORT,
                                              WINDOWS_UPDATE_URI, catalog_search_url,
                                              manufacturer_support, official_source_for_device,
                                              suitable_hardware_id)
from rundows.services.drivers.windows_update import (install_confirmed_wua_batch,
                                                     install_confirmed_wua_driver,
                                                     check_update_request)
from rundows.services.drivers.workflow import (inspect_candidate,
                                               parse_inf_catalog_names,
                                               verify_catalog_signature)

__all__ = [
    'device_inventory', 'device_type_label', 'driver_inventory', 'export_drivers',
    'install_matched_inf', 'inspect_inf', 'list_backup_infs',
    'match_connected_hardware', 'signature_status',
    'decode_windows_tool_output',
]
