"""Backward-compatible shim: re-exports from rundows.utils.cleanup."""

from rundows.utils.cleanup import clear_owned_downloads  # noqa: F401

__all__ = ['clear_owned_downloads']
