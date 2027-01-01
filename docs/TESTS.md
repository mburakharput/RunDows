# RunDows Test Sınıflandırması

RunDows test paketi `tests/<kategori>/` alt klasörlerine ayrılmıştır ve `pytest.ini` + `tests/conftest.py` ile otomatik marker atanır.

## Kategori Özeti

| Kategori | Klasör | Komut | Dosya Sayısı |
| --- | --- | --- | ---: |
| `backup_profiles` | `tests/backup_profiles/` | `python -m pytest tests/backup_profiles` | 5 |
| `core` | `tests/core/` | `python -m pytest tests/core` | 4 |
| `drivers` | `tests/drivers/` | `python -m pytest tests/drivers` | 22 |
| `localization` | `tests/localization/` | `python -m pytest tests/localization` | 7 |
| `operations` | `tests/operations/` | `python -m pytest tests/operations` | 21 |
| `packages` | `tests/packages/` | `python -m pytest tests/packages` | 36 |
| `packaging_build` | `tests/packaging_build/` | `python -m pytest tests/packaging_build` | 9 |
| `security` | `tests/security/` | `python -m pytest tests/security` | 5 |
| `ui` | `tests/ui/` | `python -m pytest tests/ui` | 23 |
| `updater` | `tests/updater/` | `python -m pytest tests/updater` | 13 |
| **Toplam** | `tests/` | `python -m pytest` | **145** |

## `backup_profiles` (5 dosya)

- `tests/backup_profiles/test_backup_preview.py`
- `tests/backup_profiles/test_backup_windows_path_regression.py`
- `tests/backup_profiles/test_cleanup_v0923.py`
- `tests/backup_profiles/test_installed_inventory_cleanup.py`
- `tests/backup_profiles/test_profiles_v0914.py`

## `core` (4 dosya)

- `tests/core/test_detailed_system_info_v0932.py`
- `tests/core/test_improvements.py`
- `tests/core/test_services.py`
- `tests/core/test_structure.py`

## `drivers` (22 dosya)

- `tests/drivers/test_device_friendly_names.py`
- `tests/drivers/test_device_inline_09272.py`
- `tests/drivers/test_device_problem_priority.py`
- `tests/drivers/test_device_root_and_manufacturer.py`
- `tests/drivers/test_device_type_09275.py`
- `tests/drivers/test_devices_v0916.py`
- `tests/drivers/test_driver_backup.py`
- `tests/drivers/test_driver_backup_async_ui.py`
- `tests/drivers/test_driver_catalog_and_health.py`
- `tests/drivers/test_driver_center_compact_toolbar.py`
- `tests/drivers/test_driver_center_switched_panels.py`
- `tests/drivers/test_driver_live_feedback_v0932.py`
- `tests/drivers/test_driver_package_display_v09276.py`
- `tests/drivers/test_driver_package_versions.py`
- `tests/drivers/test_driver_restore_worker_chain.py`
- `tests/drivers/test_driver_sources.py`
- `tests/drivers/test_driver_update_discovery_v0932.py`
- `tests/drivers/test_driver_worker_repeat_click.py`
- `tests/drivers/test_oem_driver_discovery_v0932.py`
- `tests/drivers/test_oem_driver_matching_v0932.py`
- `tests/drivers/test_verified_driver_update_v0932.py`
- `tests/drivers/test_wua_driver_install_v0932.py`

## `localization` (7 dosya)

- `tests/localization/test_i18n_and_wizard_ui.py`
- `tests/localization/test_language_repaint_v0932.py`
- `tests/localization/test_live_feedback_i18n_v0932.py`
- `tests/localization/test_remaining_store_labels.py`
- `tests/localization/test_selection_language_v0932.py`
- `tests/localization/test_store_friendly_names.py`
- `tests/localization/test_store_utf8_components.py`

## `operations` (21 dosya)

- `tests/operations/test_failed_install_reporting_v0932.py`
- `tests/operations/test_history_outcomes_v0932.py`
- `tests/operations/test_history_selection_v0932.py`
- `tests/operations/test_history_utils.py`
- `tests/operations/test_installer_error_hints_v0932.py`
- `tests/operations/test_operation_center_v0932.py`
- `tests/operations/test_operation_details_i18n_v0932.py`
- `tests/operations/test_operation_feedback_v0932.py`
- `tests/operations/test_operation_queue_drain_v0932.py`
- `tests/operations/test_operation_queue_duplicates_v0932.py`
- `tests/operations/test_operation_queue_exceptions_v0932.py`
- `tests/operations/test_operation_queue_v0932.py`
- `tests/operations/test_operation_queue_wiring_v0932.py`
- `tests/operations/test_operation_selection_memory_v0932.py`
- `tests/operations/test_operation_status_filter_v0932.py`
- `tests/operations/test_operation_summary_outcomes_v0932.py`
- `tests/operations/test_operation_summary_v0932.py`
- `tests/operations/test_operation_table_presentation_v0932.py`
- `tests/operations/test_operation_wiring_v0932.py`
- `tests/operations/test_qt_shutdown_v0932.py`
- `tests/operations/test_worker_start_failure_v0932.py`

## `packages` (36 dosya)

- `tests/packages/test_catalog_v094.py`
- `tests/packages/test_compact_upgrade_v09244.py`
- `tests/packages/test_enter_search_v09242.py`
- `tests/packages/test_failed_install_official_fallback.py`
- `tests/packages/test_install_package_progress.py`
- `tests/packages/test_install_source_ui_v09241.py`
- `tests/packages/test_install_worker_lifecycle.py`
- `tests/packages/test_installed_inventory_ui_labels.py`
- `tests/packages/test_installed_source_tabs_v0927.py`
- `tests/packages/test_installer.py`
- `tests/packages/test_inventory_alphabetical.py`
- `tests/packages/test_inventory_compact_view.py`
- `tests/packages/test_inventory_four_groups_v09274.py`
- `tests/packages/test_inventory_guid_sort.py`
- `tests/packages/test_inventory_identity_regression.py`
- `tests/packages/test_inventory_modes_v0926.py`
- `tests/packages/test_inventory_refresh_after_uninstall.py`
- `tests/packages/test_inventory_windows_components.py`
- `tests/packages/test_multisource_v098.py`
- `tests/packages/test_official_manual_downloads.py`
- `tests/packages/test_post_format_catalog.py`
- `tests/packages/test_post_install_inventory_refresh.py`
- `tests/packages/test_post_upgrade_rescan.py`
- `tests/packages/test_registry_inventory_dedup.py`
- `tests/packages/test_source_groups_v09911.py`
- `tests/packages/test_sources.py`
- `tests/packages/test_sources_v099.py`
- `tests/packages/test_third_party_sources.py`
- `tests/packages/test_toolchains.py`
- `tests/packages/test_upgrade_activity_v0932.py`
- `tests/packages/test_upgrade_retry_guard_v0932.py`
- `tests/packages/test_upgrade_retry_workflow.py`
- `tests/packages/test_upgrade_scan_failure_preserves_results.py`
- `tests/packages/test_upgrade_scan_lifecycle.py`
- `tests/packages/test_winget_regression_v096.py`
- `tests/packages/test_winget_search.py`

## `packaging_build` (9 dosya)

- `tests/packaging_build/test_installer_artifact_checks.py`
- `tests/packaging_build/test_packaging_workflow_alignment_v0932.py`
- `tests/packaging_build/test_python_build_runtime_selection.py`
- `tests/packaging_build/test_python_version_probe_quoting.py`
- `tests/packaging_build/test_source_layout.py`
- `tests/packaging_build/test_standalone_windows_build.py`
- `tests/packaging_build/test_turkish_setup_metadata.py`
- `tests/packaging_build/test_windows_exe_icon.py`
- `tests/packaging_build/test_windows_publisher_metadata.py`

## `security` (5 dosya)

- `tests/security/test_failure_detail_redaction_v0932.py`
- `tests/security/test_hardening_v0932.py`
- `tests/security/test_installer_release_safety.py`
- `tests/security/test_release_signing_memory_v0932.py`
- `tests/security/test_v080_security.py`

## `ui` (23 dosya)

- `tests/ui/test_compact_dashboard_v0932.py`
- `tests/ui/test_compact_header.py`
- `tests/ui/test_compact_pages_and_dropdown.py`
- `tests/ui/test_dashboard_card_navigation.py`
- `tests/ui/test_dashboard_details.py`
- `tests/ui/test_dashboard_scan_refresh.py`
- `tests/ui/test_dashboard_status_cards.py`
- `tests/ui/test_dashboard_v092.py`
- `tests/ui/test_dynamic_logos_v0925.py`
- `tests/ui/test_global_scrollbars.py`
- `tests/ui/test_home_control_center.py`
- `tests/ui/test_home_system_summary_v0932.py`
- `tests/ui/test_integration_v0922.py`
- `tests/ui/test_logo_single_column_v09271.py`
- `tests/ui/test_navigation_icons.py`
- `tests/ui/test_perf_and_power_features.py`
- `tests/ui/test_settings_cards_actions.py`
- `tests/ui/test_system_tools_compact.py`
- `tests/ui/test_theme_v091.py`
- `tests/ui/test_v090_design.py`
- `tests/ui/test_wizard_dynamic_progress.py`
- `tests/ui/test_wizard_integration_v0921.py`
- `tests/ui/test_wizard_state.py`

## `updater` (13 dosya)

- `tests/updater/test_all_driver_updates_v0932.py`
- `tests/updater/test_self_update_install_handoff.py`
- `tests/updater/test_self_update_workflow.py`
- `tests/updater/test_update_manifest_ascii_v0932.py`
- `tests/updater/test_update_verification.py`
- `tests/updater/test_updater_asset_paths_v0932.py`
- `tests/updater/test_updater_cffi_packaging.py`
- `tests/updater/test_updater_content_length_v0932.py`
- `tests/updater/test_updater_download_urls_v0932.py`
- `tests/updater/test_updater_manifest_name.py`
- `tests/updater/test_updater_partial_cleanup_v0932.py`
- `tests/updater/test_updater_thread_handoff_v0932.py`
- `tests/updater/test_updates.py`
