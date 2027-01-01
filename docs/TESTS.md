# RunDows Test Sınıflandırması

RunDows test paketi pytest.ini ve 	ests/conftest.py üzerinden dosya taşıma gerektirmeden **10 işlevsel kategoriye** ayrılır.

## Kategori Özeti

| Kategori | Komut | Dosya Sayısı |
| --- | --- | ---: |
| backup_profiles | python -m pytest -m backup_profiles | 5 |
| core | python -m pytest -m core | 4 |
| drivers | python -m pytest -m drivers | 22 |
| localization | python -m pytest -m localization | 7 |
| operations | python -m pytest -m operations | 21 |
| packages | python -m pytest -m packages | 36 |
| packaging_build | python -m pytest -m packaging_build | 9 |
| security | python -m pytest -m security | 5 |
| ui | python -m pytest -m ui | 23 |
| updater | python -m pytest -m updater | 13 |
| **Toplam** | python -m pytest | **145** |

## backup_profiles (5 dosya)

- test_backup_preview.py
- test_backup_windows_path_regression.py
- test_cleanup_v0923.py
- test_installed_inventory_cleanup.py
- test_profiles_v0914.py

## core (4 dosya)

- test_detailed_system_info_v0932.py
- test_improvements.py
- test_services.py
- test_structure.py

## drivers (22 dosya)

- test_device_friendly_names.py
- test_device_inline_09272.py
- test_device_problem_priority.py
- test_device_root_and_manufacturer.py
- test_device_type_09275.py
- test_devices_v0916.py
- test_driver_backup.py
- test_driver_backup_async_ui.py
- test_driver_catalog_and_health.py
- test_driver_center_compact_toolbar.py
- test_driver_center_switched_panels.py
- test_driver_live_feedback_v0932.py
- test_driver_package_display_v09276.py
- test_driver_package_versions.py
- test_driver_restore_worker_chain.py
- test_driver_sources.py
- test_driver_update_discovery_v0932.py
- test_driver_worker_repeat_click.py
- test_oem_driver_discovery_v0932.py
- test_oem_driver_matching_v0932.py
- test_verified_driver_update_v0932.py
- test_wua_driver_install_v0932.py

## localization (7 dosya)

- test_i18n_and_wizard_ui.py
- test_language_repaint_v0932.py
- test_live_feedback_i18n_v0932.py
- test_remaining_store_labels.py
- test_selection_language_v0932.py
- test_store_friendly_names.py
- test_store_utf8_components.py

## operations (21 dosya)

- test_failed_install_reporting_v0932.py
- test_history_outcomes_v0932.py
- test_history_selection_v0932.py
- test_history_utils.py
- test_installer_error_hints_v0932.py
- test_operation_center_v0932.py
- test_operation_details_i18n_v0932.py
- test_operation_feedback_v0932.py
- test_operation_queue_drain_v0932.py
- test_operation_queue_duplicates_v0932.py
- test_operation_queue_exceptions_v0932.py
- test_operation_queue_v0932.py
- test_operation_queue_wiring_v0932.py
- test_operation_selection_memory_v0932.py
- test_operation_status_filter_v0932.py
- test_operation_summary_outcomes_v0932.py
- test_operation_summary_v0932.py
- test_operation_table_presentation_v0932.py
- test_operation_wiring_v0932.py
- test_qt_shutdown_v0932.py
- test_worker_start_failure_v0932.py

## packages (36 dosya)

- test_catalog_v094.py
- test_compact_upgrade_v09244.py
- test_enter_search_v09242.py
- test_failed_install_official_fallback.py
- test_install_package_progress.py
- test_install_source_ui_v09241.py
- test_install_worker_lifecycle.py
- test_installed_inventory_ui_labels.py
- test_installed_source_tabs_v0927.py
- test_installer.py
- test_inventory_alphabetical.py
- test_inventory_compact_view.py
- test_inventory_four_groups_v09274.py
- test_inventory_guid_sort.py
- test_inventory_identity_regression.py
- test_inventory_modes_v0926.py
- test_inventory_refresh_after_uninstall.py
- test_inventory_windows_components.py
- test_multisource_v098.py
- test_official_manual_downloads.py
- test_post_format_catalog.py
- test_post_install_inventory_refresh.py
- test_post_upgrade_rescan.py
- test_registry_inventory_dedup.py
- test_source_groups_v09911.py
- test_sources.py
- test_sources_v099.py
- test_third_party_sources.py
- test_toolchains.py
- test_upgrade_activity_v0932.py
- test_upgrade_retry_guard_v0932.py
- test_upgrade_retry_workflow.py
- test_upgrade_scan_failure_preserves_results.py
- test_upgrade_scan_lifecycle.py
- test_winget_regression_v096.py
- test_winget_search.py

## packaging_build (9 dosya)

- test_installer_artifact_checks.py
- test_packaging_workflow_alignment_v0932.py
- test_python_build_runtime_selection.py
- test_python_version_probe_quoting.py
- test_source_layout.py
- test_standalone_windows_build.py
- test_turkish_setup_metadata.py
- test_windows_exe_icon.py
- test_windows_publisher_metadata.py

## security (5 dosya)

- test_failure_detail_redaction_v0932.py
- test_hardening_v0932.py
- test_installer_release_safety.py
- test_release_signing_memory_v0932.py
- test_v080_security.py

## ui (23 dosya)

- test_compact_dashboard_v0932.py
- test_compact_header.py
- test_compact_pages_and_dropdown.py
- test_dashboard_card_navigation.py
- test_dashboard_details.py
- test_dashboard_scan_refresh.py
- test_dashboard_status_cards.py
- test_dashboard_v092.py
- test_dynamic_logos_v0925.py
- test_global_scrollbars.py
- test_home_control_center.py
- test_home_system_summary_v0932.py
- test_integration_v0922.py
- test_logo_single_column_v09271.py
- test_navigation_icons.py
- test_perf_and_power_features.py
- test_settings_cards_actions.py
- test_system_tools_compact.py
- test_theme_v091.py
- test_v090_design.py
- test_wizard_dynamic_progress.py
- test_wizard_integration_v0921.py
- test_wizard_state.py

## updater (13 dosya)

- test_all_driver_updates_v0932.py
- test_self_update_install_handoff.py
- test_self_update_workflow.py
- test_update_manifest_ascii_v0932.py
- test_update_verification.py
- test_updater_asset_paths_v0932.py
- test_updater_cffi_packaging.py
- test_updater_content_length_v0932.py
- test_updater_download_urls_v0932.py
- test_updater_manifest_name.py
- test_updater_partial_cleanup_v0932.py
- test_updater_thread_handoff_v0932.py
- test_updates.py
