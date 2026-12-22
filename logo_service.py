"""Backward-compatible shim: re-exports from rundows.utils.logo."""

from rundows.utils.logo import (  # noqa: F401
    index_lookup, read_index, fetch_icon, normalized, safe_key)

__all__ = ['index_lookup', 'read_index', 'fetch_icon', 'normalized', 'safe_key']
