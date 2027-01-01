<p align="center">
  <img src="assets/rundows.svg" alt="RunDows Logo" width="96" height="96" />
</p>

<h1 align="center">RunDows</h1>

<p align="center">
  <strong>Windows için program kurma/güncelleme, OEM sürücü keşfi, sürücü yedekleme, kurulum asistanı ve sistem bakım merkezi.</strong>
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

## Öne Çıkan Özellikler

- **Program Kurulum & Güncelleme Merkezi:** Kurulu yazılımları tarama, canlı filtreleme, toplu güncelleme ve işlem kilidi ile güvenli kuyruk yönetimi.
- **Sürücü Keşfi & Yedekleme:** Donanım/OEM sürücü taraması (`rundows/services/drivers/oem.py`, `rundows/services/drivers/discovery.py`) ve işlem öncesi güvenli sürücü yedeği (`rundows/services/drivers/backup.py`).
- **İşlem Merkezi & Günlük:** Tüm kurulum, güncelleme ve bakım adımlarının canlı ilerleme takibi ve geçmiş kayıtları (`rundows/operations/center.py`, `rundows/utils/history.py`).
- **Çoklu Dil & Modern Arayüz:** Türkçe/İngilizce dil desteği (`rundows/localization/i18n.py`) ve program logoları (`rundows/utils/logo.py`).
- **İmzalı Güncelleme Güvenliği:** Uygulama içi RunDows güncellemeleri Ed25519 dijital imza ve SHA-256 bütünlük doğrulamasıyla çalışır.

---

## Kurulum & Çalıştırma

```powershell
git clone https://github.com/mburakharput/RunDows.git
cd RunDows
py -m pip install -r requirements.txt
py -3 main.py
```
*(Alternatif olarak `Baslat.bat` ile başlatabilirsiniz.)*

### Windows derleme (PackPilot)

```powershell
.\build-windows.ps1 -Version 0.9.31
```
Komut `dist/` içinde uygulamayı ve `windows-build.json` dosyasını oluşturur. Setup üretimi ve yayın yönetimi PackPilot üzerinden yapılır; mevcut Inno Setup şablonu bu komut tarafından çalıştırılmaz.

### Testleri Çalıştırma
```powershell
py -m pytest -q tests
```

Detaylı modül yapısı ve güvenlik ilkeleri için [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) dosyasına bakabilirsiniz.

---

## Proje Yapısı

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

## İndirme

Yayınlanmış kararlı Windows kurulumları [Software Releases](https://github.com/mburakharput/Software-Releases) deposunda yer almaktadır.

---

## Lisans

Bu proje [MIT Lisansı](LICENSE) altında lisanslanmıştır.
