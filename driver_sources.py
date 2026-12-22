"""Backward-compatible shim: re-exports from rundows.services.drivers.sources."""

from rundows.services.drivers import (  # noqa: F401
    catalog_search_url, manufacturer_support, official_source_for_device,
    WINDOWS_UPDATE_URI, suitable_hardware_id)

__all__ = [
    'catalog_search_url', 'manufacturer_support', 'official_source_for_device',
    'WINDOWS_UPDATE_URI', 'suitable_hardware_id',
]
