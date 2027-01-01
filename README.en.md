<p align="center">
  <img src="assets/rundows.svg" alt="RunDows Logo" width="96" height="96" />
</p>

<h1 align="center">RunDows</h1>

<p align="center">
  <strong>A Windows hub for software installation and updates, OEM driver discovery, driver backup, installation assistance, and system maintenance.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white" alt="Python 3" />
  <img src="https://img.shields.io/badge/PySide6-Qt6-41CD52?logo=qt&logoColor=white" alt="PySide6" />
  <img src="https://img.shields.io/badge/Security-Ed25519%20%2B%20SHA256-16A34A" alt="Ed25519 Signed" />
  <img src="https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white" alt="Windows" />
  <img src="https://img.shields.io/badge/License-MIT-indigo" alt="MIT License" />
</p>

<p align="center">
  <a href="README.md"><img src="docs/readme-assets/tr.svg" width="24" height="16" alt="" />&nbsp; Türkçe</a> · <a href="README.en.md"><img src="docs/readme-assets/gb.svg" width="24" height="16" alt="" />&nbsp; English</a>
</p>

---

## Key Features

- **Software Installation & Update Center:** Scan installed software, filter results in real time, perform batch updates, and manage queues securely with operation locking.
- **Driver Discovery & Backup:** Hardware/OEM driver scanning (`rundows/services/drivers/oem.py`, `rundows/services/drivers/discovery.py`) and secure driver backups before operations (`rundows/services/drivers/backup.py`).
- **Operation Center & History:** Live progress tracking and historical records for all installation, update, and maintenance steps (`rundows/operations/center.py`, `rundows/utils/history.py`).
- **Multilingual & Modern Interface:** Turkish and English language support (`rundows/localization/i18n.py`) and application logos (`rundows/utils/logo.py`).
- **Signed Update Security:** RunDows in-app updates use Ed25519 digital signatures and SHA-256 integrity verification.

---

## Installation & Launch

```powershell
git clone https://github.com/mburakharput/RunDows.git
cd RunDows
py -m pip install -r requirements.txt
py -3 main.py
```
*(Alternatively, launch using `Baslat.bat`.)*

### Windows build (PackPilot)

```powershell
.\build-windows.ps1 -Version 0.9.31
```
The script creates the application in `dist/` and writes `windows-build.json`. Setup creation and release management are handled by PackPilot; the retained Inno Setup template is not invoked by this command.

### Running Tests
```powershell
py -m pytest -q tests
```

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the module overview and safety invariants.

---

## Project Structure

```text
RunDows/
├── main.py
├── rundows/
│   ├── core/
│   ├── localization/
│   ├── operations/
│   ├── services/
│   ├── ui/
│   ├── updater/
│   ├── utils/
│   └── workers/
├── scripts/
│   ├── launch.ps1
│   └── build/
├── release_tools/
├── installer/
├── assets/
├── docs/
├── tests/
├── Baslat.bat
└── build-windows.ps1
```

---

## Download

Published stable Windows installers are available in the [Software Releases](https://github.com/mburakharput/Software-Releases) repository.

---

## License

This project is licensed under the [MIT License](LICENSE).
