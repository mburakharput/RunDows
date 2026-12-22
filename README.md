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
  <a href="README.md"><img src="https://img.shields.io/badge/Dil-Türkçe-E30A17?style=for-the-badge" alt="Türkçe" /></a>
  <a href="README.en.md"><img src="https://img.shields.io/badge/Language-English-2563EB?style=for-the-badge" alt="English" /></a>
</p>

---

## Öne Çıkan Özellikler

- **Program Kurulum & Güncelleme Merkezi:** Kurulu yazılımları tarama, canlı filtreleme, toplu güncelleme ve işlem kilidi ile güvenli kuyruk yönetimi.
- **Sürücü Keşfi & Yedekleme:** Donanım/OEM sürücü taraması (`oem_driver_discovery.py`, `driver_update_discovery.py`) ve işlem öncesi güvenli sürücü yedeği (`driver_backup.py`).
- **İşlem Merkezi & Günlük:** Tüm kurulum, güncelleme ve bakım adımlarının canlı ilerleme takibi ve geçmiş kayıtları (`operation_center.py`, `history_utils.py`).
- **Çoklu Dil & Modern Arayüz:** Türkçe/İngilizce dil desteği (`i18n.py`) ve program logoları (`logo_service.py`).
- **İmzalı Güncelleme Güvenliği:** Uygulama içi RunDows güncellemeleri Ed25519 dijital imza ve SHA-256 bütünlük doğrulamasıyla çalışır.

---

## Kurulum & Çalıştırma

```powershell
git clone https://github.com/mburakharput/RunDows.git
cd RunDows
py -m pip install -r requirements.txt
py -3 main.py
```
*(Alternatif olarak `RunDows_Baslat.bat` veya `RunDows_Baslat.ps1` ile başlatabilirsiniz.)*

### Testleri Çalıştırma
```powershell
py -m pytest -q tests
```

---

## Proje Yapısı

```text
RunDows/
├── main.py                      # Ana uygulama giriş noktası
├── operation_center.py          # Canlı işlem ve görev kuyruğu merkezi
├── driver_backup.py             # Windows sürücü yedekleme modülü
├── driver_update_discovery.py   # Sürücü güncelleme keşfi
├── oem_driver_discovery.py      # OEM üretici sürücü algılama
├── device_presentation.py       # Donanım ve cihaz ayrıntı sunumu
├── cleanup_utils.py             # Geçici dosya ve bakım temizliği
├── logo_service.py              # Uygulama logo servisi
├── i18n.py                      # Çoklu dil desteği
├── installer/                   # Kurulum paketi yapılandırmaları
└── Windows_Kurulum_Olustur.ps1  # Windows kurulum oluşturucu
```

---

## İndirme

Yayınlanmış kararlı Windows kurulumları [Software Releases](https://github.com/mburakharput/Software-Releases) deposunda yer almaktadır.

---

## Lisans

Bu proje [MIT Lisansı](LICENSE) altında lisanslanmıştır.
