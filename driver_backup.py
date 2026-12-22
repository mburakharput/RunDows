"""Backward-compatible shim: re-exports from rundows.services.drivers.backup."""

from rundows.services.drivers import (  # noqa: F401
    list_backup_infs, inspect_inf, match_connected_hardware,
    signature_status, install_matched_inf)

__all__ = [
    'list_backup_infs', 'inspect_inf', 'match_connected_hardware',
    'signature_status', 'install_matched_inf',
]
