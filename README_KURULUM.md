# RunDows 0.9.28 — Tek paket / Windows kurulum üretimi

Bu ZIP, RunDows kaynak kodunun 0.9.27.6 sürümüne kadar geliştirilmiş özelliklerini tek temiz klasörde birleştirir. Gerçek Windows `.exe` kurulumu **bu ZIP içinde hazır değildir**; Windows üzerinde derlenmelidir.

## Kurulum dosyası oluşturma

1. Windows 10/11 x64 üzerinde Python 3.12/3.13/3.14 ve [Inno Setup 6](https://jrsoftware.org/isinfo.php) yükleyin.
2. Arşivi çıkartın. `Windows_Kurulum_Olustur.bat` dosyasını çalıştırın.
3. Betik bağımlılıkları kendi `.venv-build` ortamına kurar, testleri çalıştırır ve testler başarılıysa PyInstaller + Inno Setup ile kurulum dosyasını üretir.
4. Çıktı: `output/RunDows-0.9.28-Setup-x64.exe`.
5. Test başarısızsa paketleme durur. Hataları gidermeden `-SkipTests` kullanmayın.

Normal kaynak kod çalıştırma için `RunDows_Baslat.bat` korunmuştur.

## Bilinen sınırlar

- CI/yerel Windows üzerinde derleyip kurucuyu açarak test etmek gerekir; bu paket tek başına Windows kurucusunun çalıştığını kanıtlamaz.
- Program yükleme/kaldırma ve sürücü işlemleri gerçek sistem değişiklikleridir; test ortamında doğrulanmalıdır.
- Kullanıcı verileri `%APPDATA%\RunDows` içinde bulunabilir; kurulum sırasında bu klasör silinmez.
- İmzalama anahtarı bulunmadığından EXE imzasız olacaktır. Gerçek dağıtım öncesi kod imzalama önerilir.

## Dosyalar

- `main.py`, `services.py`, yardımcı modüller: uygulama
- `assets/`: ikonlar ve görseller
- `tests/`: regresyon testleri
- `installer/rundows.iss`: Windows kurulum tanımı
- `.github/workflows/windows-installer.yml`: otomatik Windows derleme taslağı
- `docs/`: sürüm notları
