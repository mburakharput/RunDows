"""Backward-compatible shim: re-exports from rundows.operations.feedback."""

from rundows.operations.feedback import (  # noqa: F401
    operation_result, safe_failure_detail, installer_error_hint)

__all__ = ['operation_result', 'safe_failure_detail', 'installer_error_hint']
