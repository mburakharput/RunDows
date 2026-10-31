# RunDows — Windows Yönetim Merkezi

**Yayımlanan kararlı sürüm:** 0.9.31. **Geliştirme hedefi:** 0.9.32 (henüz yayımlanmadı).

RunDows, Windows için PySide6 tabanlı program kurma/güncelleme, sürücü, yedekleme, kurulum asistanı ve bakım aracıdır. Uygulama içi RunDows güncellemeleri Ed25519 imza ve SHA-256 dosya bütünlüğü kontrolünden geçer. Kaynak kod özel depoda; kurulum dosyaları ayrı genel yayın deposundadır.

## Geliştirici hızlı başlangıç

Windows'ta: `py -m pip install -r requirements.txt`, ardından `py -m pytest -q tests` ve `py -3 main.py`. Windows sürücülerini veya kurulumu değiştiren özellikler gerçek Windows ortamında açık onayla ayrıca sınanmalıdır. GitHub Actions kullanıcı talebi olmadan başlatılmaz.

## 0.9.32 geliştirme notu

İlk aşamada görev bitişinde birbirinden bağımsız worker durumlarının karışması düzeltildi, cihaz ayrıntı sunumu `device_presentation.py` modülüne ayrıldı, İngilizce alan başlıkları tamamlandı ve güncelleme kurulumunun başlatılamaması durumundaki geçici dosya temizliği güçlendirildi. Bunlar yayımlanmış sürüm değil; Windows üzerinde son doğrulama gerektirir.

---

# RunDows v0.9.22

> Önceki README ve kullanım bilgileri aşağıda korunmuştur. Değişiklikler için `RELEASE_NOTES_v0.9.22.md` dosyasına bakın.

# RunDows v0.9.13 — Güncelleme Merkezi iyileştirmesi

Bu sürüm v0.9.12 kaynak kodundan türetilmiştir. **EXE içermez.**

- Güncelleme tablosunda program adına veya paket kimliğine göre canlı filtreleme.
- Seçili güncelleme sayısını gösteren eylem düğmesi.
- Tarama ve güncelleme sırasında düğmeleri kilitleme; çift işlemi önleme.
- Güncelleme bitince yeni sürümleri otomatik yeniden tarama.
- Var olan onay, günlük ve diğer modüller korunmuştur.

Çalıştırma: `py -m pip install -r requirements.txt` ardından `py main.py`.

**Sınırlar:** Windows + winget işlemlerinin uçtan uca testi bu Linux ortamında yapılamadı. PySide6 bağımlılığı mevcut olmadığından tüm arayüz testleri çalıştırılamadı. Kullanıcıya onay verilmeden güncelleme başlatılmaz. Diğer menülerin tüm işlevleri henüz tamamlanmış değildir.

# RunDows v0.9.10 — Üçüncü Taraf Kaynaklar

Program Kurucu → Kaynak seç listesinde **3. kaynak** başlığıyla FossHub, MajorGeeks, Softpedia, Gezginler, ÜcretsizProgram ve doğrulanmamış Fullindir arama bağlantıları bulunur. Bu bağlantılar yalnızca varsayılan tarayıcıda arama açar; RunDows bu sayfalardan dosya indirmez veya kurucu çalıştırmaz. Bir sitenin listede olması güvenlik onayı değildir. Crack/keygen arşivleri güvenilir olarak sınıflandırılmaz. İndirme öncesi resmî yayıncı, lisans, SHA-256 ve Authenticode imzası kontrol edilmeli.

Bu değişiklik önceki winget/Store/GitHub ve yerel Chocolatey/Scoop birleşik aramasını korur. Windows EXE üretilmedi. Windows üzerinde arayüz/gerçek entegrasyon testi yapılmalıdır.

# RunDows v0.9.8 — Birleşik yazılım keşfi

**Yeni:** Program Kurucu içinden bir program adı arandığında winget paketleri ve GitHub üzerindeki halka açık yazılım projeleri aynı tabloda gösterilir. Winget paketleri için seçim/kurulum işlevi korunmuştur. GitHub sonuçları **yalnızca proje sayfası bağlantısıdır; kurulum veya dosya indirme yapılmaz.** GitHub API erişimi yoksa winget sonuçları yine listelenir. Microsoft Store, Chocolatey, Scoop, resmî geliştirici sayfası ve üçüncü taraf arama bağlantıları önceki gibi ayrı tarayıcı araması olarak kalır; henüz tümü uygulama içi birleşik sonuç değildir.

**Kurulum güvenliği:** GitHub'da bir depoya rastlanması, deponun resmî, güvenilir veya güvenli olduğu anlamına gelmez. Sıralama güvenlik denetimi değil arama eşleşmesidir. Kullanıcı doğrulamadığı EXE dosyalarını RunDows otomatik çalıştırmaz.

**Windows'ta çalıştırma:** `py -m pip install -r requirements.txt` ardından `py main.py`. Test: `py -m unittest discover -s tests -v`.

**Sınırlar:** Windows üzerinde winget ve PySide6 görsel testi yapılmamıştır. GitHub'ın erişim sınırı veya bağlantı hatası ilgili sonuçları boş bırakabilir. EXE bu pakette yer almıyor.

---

## v0.9.3 — Kompakt üst alan

- Üstteki üç satıra taşan tekrar eden “RunDows / Windows Kurulum ve Bakım Merkezi” başlığı kaldırıldı.
- Sayfa adı içerikte tek ve belirgin başlık olarak bırakıldı.
- Üst kenar boşluğu azaltıldı, tema değiştirme düğmesi sağ üstte korundu.
- Mevcut modüller ve menü geçişleri değiştirilmedi.

# RunDows v0.8.0 — Kur. Güncelle. Hazırla.

Windows 10/11 (x64) üzerinde çalışan Python/PySide6 masaüstü programı.

## Hızlı başlangıç

```powershell
py -m pip install -r requirements.txt
py main.py
```

## Desteklenen işlevler

- Gerçek `winget` paket kataloğu, seçim, kurulum için açık onay ve kurulum geçmişi.
- `winget upgrade` ile güncelleme taraması ve onaylı tekli/toplu güncelleme.
- `winget export` temelli tanınan uygulamaları listeleme; JSON kurulum profili dışa/içe aktarma.
- Seçilen klasörleri ZIP'e yedekleme, arşiv doğrulama, mevcut dosyaların üzerine yazmadan geri yükleme.
- `pnputil /enum-drivers` ve üçüncü taraf sürücüler için `/export-driver` (yükleme yok).
- Windows sistem raporu, ayarlar kısayolları, işlem geçmişi.
- **8 aşamalı kurulum asistanı**: ilgili ekrana yönlendirme, tamamlandı kutuları, kalıcı ilerleme durumu.
- Koyu/açık temalar, belirgin menü SVG simgeleri, isteğe bağlı marka SVG simge önbelleği.
- Uzun yedekleme/geri yükleme ve sürücü işlemlerini arka plan iş parçacığında çalıştırma.

## Güvenlik ve dürüst sınırlar

- Windows sürücüleri otomatik kurulmaz. Windows kişiselleştirmelerinin tamamını yedekleme/geri yükleme henüz desteklenmez.
- Kurulum asistanı **yalnızca rehberdir**; otomatik sistem değişikliği başlatmaz.
- `winget` tüm kurulu yazılımları tanımayabilir. Paket sürümleri ve indirme bağlantıları kendi kaynaklarına bağlıdır.
- Arşiv sınırı 10.000 dosya / 8 GiB; var olan dosya üzerine yazılmaz. Yedeklemeden önce kişisel verileri inceleyin.
- Kullanıcı verileri `%APPDATA%\RunDows` içerisinde kalır, GitHub paketine konulmaz.
- Linux üzerinde yapılan testler Windows `winget`, `pnputil`, UAC ve EXE kurulumunu doğrulamaz.
- RunDows ve marka simgeleri farklı mülkiyet/lisans kapsamına sahiptir.

## Windows EXE oluşturma

GitHub Actions iş akışı: `.github/workflows/windows-installer.yml`.
`workflow_dispatch` ile başlatıldığında kurulum dosyası Actions artifact olarak yüklenir;
`v*` etiketiyle çalıştırılırsa **taslak GitHub Release** oluşturmayı dener.
Windows runner üzerinde Python 3.12, PyInstaller ve Inno Setup 6 kullanılır.

> ÖNEMLİ: Bu pakette Windows kurulabilir EXE **bulunmaz**. GitHub Actions derlemesi henüz çalıştırılıp doğrulanmadı.

## Test

```powershell
py -m unittest discover -s tests -v
```

## v0.8.0 kaynak kodu iyileştirmeleri

- Yüklü uygulama envanteri `InventoryWorker` içinde yürütülür; UI beklemez.
- İçe aktarılan profillerin katalog dışı geçerli winget paket kimlikleri kaybolmaz. Kurulumdan önce tüm paketler açık onaya sunulur.
- Profil dışa aktarmada kullanıcı tarafından seçilen ve profil dışından gelen paketler birleştirilir.
- ZIP geri yükleme tüm hedefleri çıkarma öncesinde kontrol eder: hedef klasör dışına çıkma, mevcut dosyanın üzerine yazma, Windows'ta büyük/küçük harf yol çakışması, şüpheli sıkıştırma oranı.
- **Sınırlar:** Bunlar Windows üzerinde entegrasyon testi yerine geçmez. Windows ayarlarının otomatik aktarımı ve sürücü otomatik yükleme bilinçli olarak desteklenmez. EXE bu sürümde üretilmedi.


## v0.9.0 Birleşik Görsel Tasarım
- Profesyonel ana sayfa hiyerarşisi, renklendirilmiş SVG kart simgeleri ve modern koyu/açık görünüm.
- Mevcut veri işleme, kurulum, güncelleme, profil ve yedekleme servisleri değiştirilmedi.
- Ana sayfa istatistikleri gerçek tarama yapılmadığında örnek sayı olarak gösterilmez.
- Windows üzerinde görsel çalışma testi yapılmalıdır.


## v0.9.1 Tema düzeltmesi
- Koyu tema aydınlatıldı: zemin, sol menü, kart ve düğme tonları yumuşatıldı.
- Hem açık hem koyu temada QLabel arka planı saydam yapıldı: gri/siyah metin şeritleri kaldırıldı.
- Sayfa, kurulum, güncelleme ve veri işleme davranışları değiştirilmedi.
- Windows üzerinde görsel test gerektirir.


## v0.9.2 — Sol menü: 1. adım (Ana Sayfa)

- Ana Sayfa bilgisayarın gerçek işletim sistemi, disk kullanımı ve winget kullanılabilirliği bilgisini gösterir.
- Yedekleme geçmişinden son yedek tarihi; işlem günlüğünden son 5 işlem gösterilir.
- Yenile butonu ve İşlem Geçmişi geçişi eklendi.
- Ana Sayfa veya İşlem Geçmişi sol menüden tekrar açılınca veriler tazelenir.
- İşlem başlatma/yazma yoktur; sistem verileri salt okunur. Gerçek winget ve Windows çalışması yerel Windows ortamında kontrol edilmelidir.
- Bu sürümün odağı Ana Sayfa'dır; diğer menüler daha sonraki adımlarda geliştirilecektir.


## v0.9.4 — Program Kurucu
- “Yüklüleri tara” ile winget export üzerinden Windows envanterini arka planda alır.
- Mevcut katalogdaki yüklü paketleri işaretler, kurulum için yeniden seçilmelerini engeller.
- Profil paketleri ve katalog seçimleri gerçek kurulumdan önce tek onayda listelenir.
- Bu envanter yalnızca winget tarafından tanınan paketler için geçerlidir.
- Windows üzerinde gerçek winget testi ayrıca yapılmalıdır.


## v0.9.5 — Winget katalog araması
Program Kurucu içinde en az iki karakter yazıp Enter veya **Winget üzerinde ara** düğmesine basın. Sonuçlar winget arama tablosundan doğrulanmış paket kimlikleriyle eklenir, seçimler kurulum öncesi onay ekranında gösterilir. Arama çevrimiçi kaynak ve Windows winget gerektirir. Bu özellik uygulama ikonlarını garanti etmez.


### v0.9.6: Winget kaynak ve tablo düzeltmesi
Winget arama ve güncelleme tabloları artık tek çizgili sütun ayraçlarını da okur. WinRAR (RARLab.WinRAR) başlangıç kataloğunda görünür. Paketlerin güncellenebilir olması, winget kaynağı, yüklü program eşleşmesi ve sürüme bağlıdır.


## v0.9.7 Çok kaynaklı program keşfi

Program Kurucu: Winget içi aramaya ek Microsoft Store, GitHub, Chocolatey, Scoop, resmî geliştirici araması ve isteğe bağlı Fullindir.com bağlantısı eklendi. Web kaynakları dış tarayıcıda açılır, uygulama harici EXE dosyasını otomatik indirmez veya çalıştırmaz. Arama sonuçları otomatik olarak güvenilir kabul edilmez; kaynak ve imza doğrulaması gerekir. Bu sürüm çevrimiçi kaynaklar arasında tek bir birleşik sonuç listesi oluşturmaz.

## v0.9.9 — Çok kaynaklı arama devamı

- Program Kurucu'nun **Tüm kaynaklarda ara** komutu artık `winget` ana kaynağını, Microsoft Store'un `msstore` kaynağını ve GitHub depolarını birlikte arar.
- Chocolatey CLI (`choco`) ve Scoop CLI (`scoop`) bilgisayarda **zaten kuruluysa**, bunların arama sonuçları da aynı listede gösterilir. Bu araçlar otomatik kurulmaz; kurulu değillerse durum mesajında belirtilir.
- Chocolatey paketleri ve Scoop sonuçları **inceleme bağlantısıdır**; RunDows bunları sessizce kurmaz. Resmî geliştirici siteleri ve üçüncü taraf kaynakların araması tarayıcıya yönlendirilir.
- Sonuçların kaynağı açık yazılır. Microsoft Store ile Chocolatey/Scoop paketlerinin sürümü winget paketinin sürümüymüş gibi sunulmaz.
- WinRAR dahil tüm yazılımların tüm kaynaklarda bulunması garanti değildir. Her kaynağın erişilebilirliğine, yerel araçların varlığına ve arama sonuçlarına bağlıdır.
- Windows üzerindeki canlı kaynak sonuçları bu geliştirme ortamında test edilmemiştir. İşlem sırasında kullanıcı onayı gerektiren eski winget kurulum davranışı korunur.


## v0.9.11 — Üç kaynak grubu
Program Kurucu'daki web arama kaynakları *Paket yöneticileri*, *Resmî ve açık kaynak* ve *Üçüncü taraf kataloglar* şeklinde ayrıldı. Kullanıcının sağladığı fullprogramlarindir.net ve warezturkey.me adresleri, ek olarak FileHippo, FileHorse ve Uptodown için arama bağlantıları eklendi. Bu sitelere erişim veya kurulum dosyasının çalışırlığı/güvenliği garanti edilmez. Dış bağlantılar tarayıcıda açılır; RunDows bu sitelerden kurucu indirmez, lisans korumasını aşmaz veya otomatik çalıştırmaz.


## v0.9.12 — Kaynak karşılaştırma ve sonuç filtreleme
- Birleşik arama sonuçları winget, Microsoft Store, GitHub, Chocolatey ve Scoop olarak filtrelenebilir.
- Aynı ada sahip kaynak sonuçları sadece *görüntü düzeyinde* karşılaştırılır; farklı paket kimlikleri birleştirilmez.
- Kaynak türü ve kurulum güvenlik sınırı açıkça belirtilir. Üçüncü taraf dış kataloglar otomatik indirme/kurma yapmaz.
- Windows gerçek uçtan uca testleri henüz yapılmadı. EXE üretilmedi.

## v0.9.14 — Kurulum Profilleri

- Kayıtlı profiller tablo hâlinde listelenir ve seçilebilir.
- Yeni profil oluşturma, profil adı/paket listesi düzenleme, klasör yolu tercihi ekleme ve onaylı silme eklendi.
- Seçili profili JSON olarak dışa aktarma, JSON içe aktarma ve Program Kurucu'ya kurulum seçimi olarak aktarma eklendi.
- Klasör yolları yalnızca referans olarak kaydedilir; klasör içerikleri, parolalar veya lisans anahtarları profillere gömülmez.
- Profil importu veya kurulum listesine aktarılması hiçbir programı kendiliğinden kurmaz; kurulum için ayrıca onay gerekir.
- Windows üzerinde PySide6 arayüz testi gereklidir. EXE üretilmedi.


## v0.9.15 — Dosya ve Ayarlar
- Yedek arşivleri klasörde listelenir; seçilen ZIP'in içeriği, dosya boyutları ve SHA-256 değeri önizlenir.
- Geri yükleme öncesinde tüm yollar, boyutlar, dosya çakışmaları doğrulanır ve toplam dosya sayısı onay ekranına gelir.
- Mevcut dosyalara yazma yapılmaz; kullanıcı açıkça hedef seçer.
- Windows görsel/doğrudan dosya işlemi doğrulaması henüz yapılmadı.


## v0.9.16 — Donanım Tarama
- PnPUtil bağlı/sorunlu aygıt taraması, donanım kimliği ve sürücü alanları; canlı arama ve sorun filtresi.
- Tarama arka plan iş parçacığında; hiçbir sürücü kurulmaz.
- Windows ve PnPUtil sürümüne göre alanlar farklı olabilir. Windows gerçek donanım testi yapılmadı.

## v0.9.17 — Resmî sürücü kaynakları
- Sürücü Merkezi: Windows Update ve Microsoft Update Catalog bağlantıları.
- Donanım tarama penceresi: Seçili aygıtın VEN/VID donanım kimliğini kullanarak Catalog araması; tanınan üreticilerin resmî destek sayfasına geçiş.
- Donanım kimliği veya üretici belirsizse otomatik arama yapılmaz, güvenli uyarı gösterilir.
- **Sürücü indirme, güncelleme ve kurma yoktur.** Üretici/model ve sürücü imzasını kullanıcı doğrulamalıdır.
- Bu sürümde Windows üzerinde GUI testi yapılmadı. test_sources_v099.py testi PySide6 kurulu olmayan sistemde toplanamıyor.


## v0.9.18–0.9.19 Sürücü yedekleri ve Kurulum Asistanı
- Yerel yedek klasöründeki INF dosyalarını listeler ve donanım kimliklerini gösterir.
- Geri yükleme öncesi bağlı cihaz kimlikleri ile eşleşme şarttır. Kullanıcı ayrı bir onay verir.
- Windows PnPUtil imza/katalog doğrulamasını yürütür. RunDows imzayı önceden doğruladığını iddia etmez.
- Seçilen INF, PnPUtil üzerinden yüklenebilir; işlem otomatik veya sessiz değildir. Yönetici izni gerekebilir.
- Kurulum Asistanı sürücü adımından ilgili sayfaya geçiş yapar; adım kullanıcı tarafından tamamlandı işaretlenir.
- Windows ortamında gerçek sürücü kurulum testi yapılmamıştır. Önce test cihazında deneyin.

## v0.9.20 — Sistem Araçları, İşlem Geçmişi, Ayarlar
- Windows başlangıç, depolama, güncelleme ve sistem bilgisi sayfalarına güvenli kısayollar.
- Sistem raporunu önizleme ve JSON biçiminde kaydetme.
- İşlem geçmişi araması, sonuç filtresi ve Türkçe karakter uyumlu CSV dışa aktarma.
- Koyu/açık tema tercihini QSettings ile sonraki açılışlara kaydetme; veri klasörü kısayolu.
- Windows ve PySide6 görsel/entegrasyon testleri hâlâ gerekli. EXE üretilmedi.

## v0.9.21 — Kurulum Asistanı bütünleştirme

- Sekiz adım mevcut sol menü bölümlerine bağlıdır.
- İlk tamamlanmamış adıma gitme düğmesi ve ilerlemeyi onayla sıfırlama eklendi.
- Tamamlanma işaretleri yerel `wizard-state.json` dosyasında atomik olarak kaydedilir.
- Bir adımın bitirilip bitirilmediğine kullanıcı karar verir; otomatik kurulum veya sürücü değişimi yapılmaz.
- Bu pakette EXE oluşturulmadı. Windows/PySide6 uçtan uca testi henüz yapılmadı.


## Test düzeltmesi (v0.9.21.1 kaynak paketi)
- Türkçe Windows cp1254 nedeniyle kaynak kod test okumaları açık UTF-8 ile yapılıyor.
- Program Kurucu'nun 6 sütunlu güncel arayüzü ve güncel sürüm numarası test beklentilerine işlendi.
- Windows'a özgü güvensiz ZIP girişlerini engelleyen denetim için ek taşınabilir regresyon testi var.
- Windows üzerinde sürücü yükleme / winget işlemleri doğrulanmış değildir.


## v0.9.21.2 Windows ZIP regression fixture fix
- ZIP test fixtures now preserve literal backslashes in filenames on Windows; tests confirm member names before asserting rejection.
- `inspect_backup` continues to reject raw backslashes, traversal, reserved Windows device names, and unsafe paths.
- This patch changes no restoration behavior and does not automatically modify user backups.


## Windows üzerinde tek tıkla başlatma

ZIP arşivini tamamen çıkartıp `RunDows_Baslat.bat` dosyasına çift tıklayın. Başlatıcı Python 3 ve PySide6 kurulumunu kontrol eder. PySide6 eksikse `requirements.txt` içindeki paketleri yüklemek için onay ister; onay verilmezse yükleme yapmaz. Hata oluşursa konsol penceresi açık kalır. Testler için kullanılan `QT_QPA_PLATFORM=offscreen` ayarını görünür başlatma sırasında kaldırır. Alternatif: `py main.py`.


## v0.9.23 — Arayüz ve geçici dosyalar
- Seçim listeleri için koyu/açık tema stili ve daha geniş satırlar.
- Merkezi Türkçe QMessageBox düğmeleri: Evet/Hayır/Tamam/İptal vb.
- Yalnızca RunDows tarafından yönetilen `temp-downloads` klasörü, kurulum/güncelleme bittiğinde temizlenir.
- **Winget geçici indirmeleri:** Winget kendi kurulum dosyalarını yönetir; RunDows başka süreçlerin kullanabileceği Windows Temp veya winget önbelleğini topluca silmez. Artıklar için garantili temizlik iddiası yoktur.
