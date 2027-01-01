"""Automatic functional categorization for RunDows pytest suite.

Assigns one primary category marker to every test file based on its filename
without moving files on disk (preserving existing relative path invariants).
"""
from __future__ import annotations

from pathlib import Path

import pytest

# Ordered classification rules: first match wins.
CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    ('updater', (
        'updater', 'self_update', 'update_manifest', 'update_verification', 'updates',
    )),
    ('security', (
        'security', 'hardening', 'redaction', 'release_signing', 'safe',
    )),
    ('drivers', (
        'driver', 'device', 'oem', 'wua',
    )),
    ('packaging_build', (
        'build', 'exe_icon', 'publisher_metadata', 'setup_metadata',
        'packaging_workflow', 'installer_artifact', 'installer_release',
        'python_build', 'python_version_probe', 'cffi', 'source_layout',
    )),
    ('backup_profiles', (
        'backup', 'profile', 'cleanup',
    )),
    ('operations', (
        'operation', 'history', 'worker_start_failure', 'qt_shutdown',
        'failed_install_reporting', 'installer_error_hints',
    )),
    ('localization', (
        'i18n', 'language', 'friendly_names', 'remaining_store_labels',
        'store_utf8', 'turkish',
    )),
    ('packages', (
        'winget', 'multisource', 'source_groups', 'sources', 'third_party',
        'toolchain', 'catalog', 'inventory', 'install', 'upgrade',
        'post_format', 'post_install', 'post_upgrade', 'official_manual',
        'enter_search',
    )),
    ('ui', (
        'dashboard', 'compact', 'home_', 'logo', 'navigation', 'scrollbar',
        'settings_cards', 'system_tools', 'theme', 'wizard', 'design',
        'integration_v0922', 'perf_and_power',
    )),
    ('core', (
        'structure', 'services', 'improvements', 'detailed_system_info',
    )),
]

DEFAULT_CATEGORY = 'core'


def classify_test_file(filename: str) -> str:
    """Return the primary functional category marker for a test filename."""
    low = Path(filename).name.casefold()
    for category, keywords in CATEGORY_RULES:
        if any(keyword in low for keyword in keywords):
            return category
    return DEFAULT_CATEGORY


def pytest_collection_modifyitems(config, items):
    for item in items:
        category = classify_test_file(str(item.path))
        item.add_marker(getattr(pytest.mark, category))
