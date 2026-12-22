"""Backward-compatible shim: re-exports from rundows.operations.queue."""

from rundows.operations.queue import OperationQueue  # noqa: F401

__all__ = ['OperationQueue']
