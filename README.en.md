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
  <a href="README.md"><img src="https://img.shields.io/badge/Dil-Türkçe-E30A17?style=for-the-badge" alt="Türkçe" /></a>
  <a href="README.en.md"><img src="https://img.shields.io/badge/Language-English-2563EB?style=for-the-badge" alt="English" /></a>
</p>

---

## Key Features

- **Software Installation & Update Center:** Scan installed software, filter results in real time, perform batch updates, and manage queues securely with operation locking.
- **Driver Discovery & Backup:** Hardware/OEM driver scanning (`oem_driver_discovery.py`, `driver_update_discovery.py`) and secure driver backups before operations (`driver_backup.py`).
- **Operation Center & History:** Live progress tracking and historical records for all installation, update, and maintenance steps (`operation_center.py`, `history_utils.py`).
- **Multilingual & Modern Interface:** Turkish and English language support (`i18n.py`) and application logos (`logo_service.py`).
- **Signed Update Security:** RunDows in-app updates use Ed25519 digital signatures and SHA-256 integrity verification.

---

## Installation & Launch

```powershell
git clone https://github.com/mburakharput/RunDows.git
cd RunDows
py -m pip install -r requirements.txt
py -3 main.py
```
*(Alternatively, launch using `RunDows_Baslat.bat` or `RunDows_Baslat.ps1`.)*

### Running Tests
```powershell
py -m pytest -q tests
```

---

## Project Structure

```text
RunDows/
├── main.py                      # Main application entry point
├── operation_center.py          # Live operation and task queue center
├── driver_backup.py             # Windows driver backup module
├── driver_update_discovery.py   # Driver update discovery
├── oem_driver_discovery.py      # OEM driver detection
├── device_presentation.py       # Hardware and device detail presentation
├── cleanup_utils.py             # Temporary file cleanup and maintenance
├── logo_service.py              # Application logo service
├── i18n.py                      # Multilingual support
├── installer/                   # Installer configurations
└── Windows_Kurulum_Olustur.ps1  # Windows installer builder
```

---

## Download

Published stable Windows installers are available in the [Software Releases](https://github.com/mburakharput/Software-Releases) repository.

---

## License

This project is licensed under the [MIT License](LICENSE).
