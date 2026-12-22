"""Backward-compatible shim: re-exports from rundows.localization.i18n."""

from rundows.localization.i18n import translate  # noqa: F401

__all__ = ['translate']
