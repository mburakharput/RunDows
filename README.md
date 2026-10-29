# RunDows

Windows için program kurma, güncelleme, aygıt/sürücü görüntüleme ve sistem araçları içeren PySide6 uygulaması.

**Kaynak kodlar bu özel depoda tutulur.** Windows kurulum dosyaları yalnızca [uygulama-guncellemeleri](https://github.com/mburakharput/uygulama-guncellemeleri/releases) adlı herkese açık depoda `RunDows-vSÜRÜM` etiketleriyle yayımlanacaktır.

## Derleme

`.github/workflows/windows-installer.yml` yalnız `workflow_dispatch` ile elle başlatılır. Varsayılan `publish=false`; EXE önce özel Actions artifact'ı olarak oluşur. `publish=true` seçildiğinde `PUBLIC_RELEASE_TOKEN` secret'ı ile ortak depoya yüklenir.

Kaynak dosyaların, özellikle `main.py`, `requirements.txt`, `installer/rundows.iss`, `assets/` ve `tests/` klasörlerinin kök dizine yüklenmesi gerekir. Bu dosyalar tamamlanmadan Actions çalıştırılmamalıdır.

**Durum:** Kaynak yükleme ve gerçek Windows derlemesi henüz bekliyor; Actions limiti doluyken hiçbir derleme başlatılmadı.
