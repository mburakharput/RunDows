"""Backward-compatible shim: re-exports from rundows.services.packages.sources."""

from rundows.services.packages import (  # noqa: F401
    SEARCH_PROVIDERS, SOURCE_GROUPS, providers_in_group, discovery_url,
    is_external_unverified)

__all__ = [
    'SEARCH_PROVIDERS', 'SOURCE_GROUPS', 'providers_in_group',
    'discovery_url', 'is_external_unverified',
]
