# RunDows Architecture Overview

RunDows is a PySide6 (Qt 6) desktop application for Windows that unifies software installation/updates, OEM & Windows Update driver discovery, safe driver backup/restore, file backup archives, installation profiles, and system maintenance.

## Module Layout

| Path | Responsibility |
| --- | --- |
| `main.py` | Process entry point, Qt main window (`Main`), and background `QThread` workers (`InstallWorker`, `UpgradeWorker`, `WingetSearchWorker`, `SelfUpdateWorker`, etc.). |
| `rundows/__init__.py` | Single source of truth for `APP_VERSION`. |
| `rundows/core/` | Shared constants (`constants.py`) and runtime paths (`paths.py`). |
| `rundows/localization/` | Turkish / English translation table and lookup (`i18n.py`). |
| `rundows/operations/` | Operation center state, secret redaction, serial queue scheduler, and user feedback formatting. |
| `rundows/services/backup/` | Safe ZIP creation, raw central/local header verification, compression-ratio guard, and non-overwriting restore. |
| `rundows/services/drivers/` | PnP device inventory, Windows Update Agent (WUA) discovery & confirmed installs, Dell/HP read-only OEM scans, and catalog-signed local INF workflow. |
| `rundows/services/inventory/` | Registry + Appx installed-program inventory, safe uninstall command builder, and `winget export` reader. |
| `rundows/services/packages/` | Discovery source groups and URL builders. |
| `rundows/services/profiles/` | JSON installation profile import/export with strict schema and package-ID validation. |
| `rundows/services/system/` | Privacy-conscious read-only hardware/OS summary and report generation. |
| `rundows/updater/` | Fail-closed Ed25519 + SHA-256 self-update downloader and verifier. |
| `rundows/utils/` | CSV history export (with formula-injection neutralization), owned-temp cleanup, device formatting, and Simple Icons logo cache. |
| `rundows/workers/` | Reusable background `QThread` workers (`InventoryWorker`, `TaskWorker`, `DriverBulkInstallWorker`). |
| `release_tools/` | Release signing (`sign_release.py`) and publishing scripts. |
| `scripts/build/` | Icon generation and Windows version-info helpers used by `build-windows.ps1`. |

## Key Safety Invariants

- **No silent shell execution:** Subprocess invocations pass argument lists without `shell=True`.
- **Fail-closed updates:** Self-updates verify Ed25519 manifest signatures, asset URLs, exact sizes, and SHA-256 hashes before exposing an installer.
- **Backup before driver changes:** WUA and local INF updates require a verified `pnputil /export-driver` backup and explicit device hardware-ID re-verification before installing.
- **Strict ZIP restoration:** Archive inspection validates raw central directory/local headers, blocks symlinks and Windows reserved names, checks compression ratios, and refuses to overwrite existing files.
- **Redacted diagnostics:** Operation logs redact bearer tokens, passwords, and API keys before display.
- **CSV safety:** Exported history neutralizes cells starting with spreadsheet formula prefixes (`=`, `+`, `-`, `@`, `\t`, `\r`).

## Running Tests

```powershell
python -m pytest -q tests
```
