# RunDows 0.9.32 — Geliştirme aşaması (yayımlanmadı)

- Kurulum, güncelleme ve uygulama içi sürücü görevleri aynı FIFO başlatma kuyruğuna bağlandı; sıradaki QThread önceki görev finished sinyali verdikten sonra başlıyor.
- Henüz başlamamış kurulum ve güncelleme görevleri Winget başlatılmadan iptal edilebiliyor. Kuyruk sırası ve erken iptal testleri eklendi.
- Harici kaldırıcılar ile salt-okunur bazı arka plan taramaları bu yürütme kuyruğuna henüz bağlı değil; manuel test planında açıkça belirtildi.


- Birleşik İşlem Merkezi artık iptal isteğini (`cancelling`) iptal edildi sonucundan ayrı gösteriyor; gerçek sonuç yalnızca worker bitince yazılıyor.
- İşlem listesinde çalışan ve iptal bekleyen görevler öncelikli, ardından sıradakiler ve tamamlanan kayıtlar gösteriliyor. Bu görünüm mevcut worker'ları yeniden zamanlamaz.


### Birleşik İşlem Merkezi (geliştirme)
- Ana Sayfa'ya kurulum, güncelleme, kaldırıcı başlatma ve sürücü görevlerinin durumlarını izleyen ortak tablo eklendi. Mevcut worker akışları korundu.
- İşlem adı, aşama, ilerleme ve sonuç durumları; isteğe bağlı teknik kayıt paneli, kopyalama ve TXT dışa aktarma eklendi.
- İşlem kayıtları sınırlı bellekte tutuluyor, yaygın hassas değerler maskeleniyor ve worker çıktılarından çıkış kodları ayrıştırılıyor.
- Kurulum/güncelleme iptal istekleri işlem merkezinde gösteriliyor. Harici kaldırıcı için doğrulanmamış başarı bildirilmez.
- Başarısız/iptal edilen kurulumlarda uygulamaya ait geçici indirmeler korunuyor. Tam başarıda yalnızca sahip olunan temp-downloads alanı temizleniyor.
- Birim testleri ve Windows manuel test senaryoları ISLEM_MERKEZI_TEST_PLANI.md içine kaydedildi.


- Ed25519 yayın imzalama aracı büyük Windows kurulum dosyalarının SHA-256 özetini artık 1 MiB parçalarla hesaplıyor; imzalı manifest alanları değiştirilmedi.
- Parçalı özet hesaplama ve manifest sözleşmesi için regresyon testleri eklendi.


- Manuel GitHub Actions paketlemesi ile yerel Windows paketlemesi aynı doğrulamalı betiği kullanıyor; simge, sürüm bilgisi, PyNaCl/cffi ve Inno Setup kontrolleri ortaklaştırıldı.
- Action çalıştırma isteğindeki sürüm, kaynak kod ve `release-config.json` sürümüyle eşleşmezse paketleme durduruluyor. Yayın otomatik başlamıyor.


- Kesilen veya eksik kalan güncelleme indirmeleri artık kısmi EXE dosyası bırakmıyor; bildirilen Content-Length ile alınan bayt sayısı eşleşmek zorunda. Ağ kesintisi ve dosya temizliği için testler eklendi.


- Güncelleme indirmesinde `Content-Length` üst sınır kontrolü ve sınırı aşmadan duran parçalı okuma eklendi. Geçersiz boyut bilgisi indirme dosyası oluşturulmadan reddediliyor.
- Ağ erişimi gerektirmeyen indirme boyutu ve yönlendirme testleri eklendi.


- Güncelleme dosyalarının indirme başlangıcında HTTPS, GitHub alan adı, beklenen yayın yolu ve dosya adları yeniden doğrulanıyor. Geçersiz URL'ler indirme ve geçici klasör oluşturma öncesinde engelleniyor.
- Sahte/yönlendirilmiş adresleri reddetme ve geçerli dosya adreslerini kabul etme regresyon testleri eklendi.


- Uygulama içi güncellemede indirilecek dosyaların isimleri ve sürüm etiketi geçici dizin oluşturulmadan doğrulanıyor; beklenmeyen veya dizin dışına çıkabilecek adlar reddediliyor.
- Geçersiz dosya adı, sürüm ve etiket için indirme başlamadığını kontrol eden regresyon testleri eklendi.


- İmzalı güncelleme manifestindeki sürüm numaralarının yalnızca ASCII rakamlardan oluşması zorunlu hâle getirildi; güncelleme arayıcısındaki sürüm doğrulama kuralıyla tutarlılaştırıldı.
- Unicode rakamlarla hazırlanmış sürüm etiketlerini reddeden güvenlik regresyon testleri eklendi.


- Gerçek Qt penceresinde çalışan iş parçacığı varken kapanışın engellendiğini, işlem bitince kapanışın mümkün olduğunu ve worker referansının erken kaybolmadığını doğrulayan testler eklendi.


- Uygulama içi güncelleme kurulumu başlatıldığında uygulamanın QThread sonuç sinyali içinden erken kapanması önlendi; kapanış güncelleme worker'ının `finished` sinyalinden sonrasına ertelendi.
- Güncelleme teslim akışında QThread yaşam döngüsüne yönelik regresyon testi eklendi.


- Donanım taraması, aygıt sorun açıklaması, güncelleme aşamaları ve kurulum/güncelleme durdurma geri bildirimleri seçili dilde gösteriliyor.
- Çalışma sırasında oluşturulan bu metinler için regresyon testleri eklendi.


- Dil geçişinde İşlem Geçmişi tablosunun seçili kaydı, kayıt alanları üzerinden tekrar bulunarak korunuyor. Qt tablo testi eklendi.


- Türkçe/İngilizce geçişi sırasında seçili aygıt, cihaz örnek kimliği; seçili güncelleme satırı, Winget paket kimliği üzerinden yeniden bulunarak korunuyor.
- Liste sırası değişse bile yanlış satıra odaklanılmaması için gerçek Qt tablolarını kullanan seçim testi eklendi.


- Dil değiştirildiğinde geçmiş, sürücü ve güncelleme listeleri yeni sistem taraması başlatılmadan önbellekteki verilerle yeniden çiziliyor.
- Gerçek Qt geçmiş tablosunda Türkçe/İngilizce geçişini doğrulayan test eklendi.


- Program Kurucu, başarısız winget paketlerinin kimliklerini işlem ekranında gösteriyor ve kurulum geçmişine `failed_packages` alanıyla kaydediyor.
- Resmî alternatif bağlantısı bulunmayan başarısız paketler de raporda korunuyor; hiçbir alternatif indirme veya kurulum otomatik başlatılmıyor.
- Başarı/başarısızlık satırları ve başarısız paket açıklamaları dil seçimine uyarlanıyor. Regresyon testleri eklendi.


- İşlem Geçmişi filtrelemesinde `Başarısız` kaydının başarı kategorisine yanlışlıkla girmesine neden olan alt dize eşleşmesi düzeltildi.
- İngilizce işlem türü etiketleri ve kurulum/güncelleme sonuç günlükleri seçili dilde gösteriliyor; ham geçmiş ve CSV verisi değiştirilmiyor.
- Başarılı, başarısız ve bilinmeyen işlem durumları için yeni testler eklendi.

- Kurulum ve program güncelleme sonuçları ortak, Türkçe/İngilizce durum gösterimine taşındı; kısmi başarısızlık artık başarıyla aynı başlık altında sunulmuyor.
- RunDows uygulama içi güncelleme hata mesajları seçili dile göre gösteriliyor, uzun/çok satırlı teknik ayrıntılar görünümde sınırlandırılıyor.
- `operation_feedback.py` adlı Qt bağımsız sunum modülü ve testleri eklendi.

- Genel arka plan işlemlerinin bitişinde, sürücü yedek inceleme görevine ait durumun yanlışlıkla sıfırlanması giderildi.
- Genel görev temizliği kendi QThread örneğine bağlandı ve tamamlanınca referanslar temizleniyor.
- Aygıt ayrıntıları için `device_presentation.py` eklendi; Türkçe/İngilizce başlıklar cihaz kimliklerini değiştirmeden gösteriliyor.
- Doğrulanmış RunDows kurucusu Windows tarafından başlatılamazsa RunDows'a ait geçici indirme klasörü temizleniyor.
- Arka plan görevi, dil ve güncelleme başarısızlık akışları için regresyon testleri eklendi.
- Çalışan görev sırasında uygulamayı kapatma, gerçek Windows sürücü/winget işlemleri ve kurulumu otomatikleştirilmiş uçtan uca test etme sonraki doğrulama adımlarıdır.
- 0.9.31 kaynak sürüm numarası paketleme kararı verilene kadar korunmuştur. Yayın ya da GitHub Actions çalıştırılmadı.

---

# RunDows — Birleştirilmiş değişiklik günlüğü

# RunDows v0.9.22 — Bütünleşik Kararlılık

## Değişiklikler
- Windows üzerinde `WingetSearchWorker` artık `msstore` aramasını gerçekten çalıştırır. Önceki sürümde bu blok yanlışlıkla `sys.platform != 'win32'` dalındaydı.
- Microsoft Store taraması başarısız olduğunda sonuç yerine açıklayıcı uyarı iletilir.
- Güncelleme işlemi bitince ana sayfa özeti de yenilenir.
- Kurulum Asistanı, profil-yedek-geri yükleme, geçmiş CSV ve 10 menü navigasyonu için `tests/test_integration_v0922.py` eklendi.
- Testteki eski sürüm beklentisi 0.9.22'ye güncellendi.

## Doğrulama
- Bu Linux ortamında PySide6 kurulu değil: 70 test geçti, 1 Qt testi atlandı, 4 alt test geçti. Mevcut PySide6 kullanan `tests/test_sources_v099.py` modülü bu ortamda hariç tutuldu.
- Windows'ta tam test için: `py -m pytest tests -q` ve `QT_QPA_PLATFORM=offscreen` (PowerShell komutu aşağıda).
- Windows üzerinde gerçek winget/microsoft store, program kurulumu ve sürücü değiştirme işlemleri burada çalıştırılmadı.

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
py -m pytest tests -q
```

## Güvenlik
- Program kurma/güncelleme, yedek geri yükleme ve sürücü kurulumu öncesindeki onay korundu.
- Bu sürüm EXE veya imzalı yükleyici içermez.


---

# RunDows v0.9.23

- Türkçe onay ve bilgi düğmeleri (Evet/Hayır/Tamam/İptal)
- Açılır seçim kutularında renk, kenar yumuşatma ve satır boşlukları
- Kurulum ve güncelleme tamamlandığında yalnızca RunDows'a özel geçici indirme klasörünün güvenli temizliği
- Winget indirmeleri için Windows Temp veya ortak önbellek silinmez; winget kendi temizliğini yönetir
- Önceki .bat/.ps1 başlatıcılar korunmuştur


---

# RunDows v0.9.24.1 — Kurulabilir kaynak ayrımı

- GitHub/diğer bağlantılarda Seç sütununda "—" ve açıklayıcı tooltip var.
- Kurulum düğmesi yalnızca gerçekten seçili Winget paketi varsa etkin.
- Seçilen paket sayısı ve uyarılar sadece Winget kurulumu olduğunu belirtiyor.
- Güvenliği doğrulanmamış GitHub projeleri otomatik indirilmiyor ya da çalıştırılmıyor.


---

# RunDows v0.9.24.2 — Enter ile arama

- Program Kurucu arama kutusunda Enter mevcut çok kaynaklı aramayı başlatır (mevcut davranış korunmuştur).
- Güncelleme Merkezi arama kutusunda Enter: ilk tarama yapılmamışsa Winget güncelleme taramasını başlatır; sonuçlar varsa filtreyi uygular ve eşleşme sayısını gösterir.
- Güncelleme taraması devam ederken tekrar Enter gereksiz işlem başlatmaz.
- Kaynak türü ve güvenlik kısıtları korunur.


---

# RunDows v0.9.24.3 — Güncelleme listesi görünümü

- Güncelleme listesindeki satır numaraları kaldırıldı; paket sayısı üstte zaten görüntüleniyor.
- Seçim kutuları 19×19 piksele büyütülüp 54 piksel genişliğinde sabit sütunda ortalandı.
- Logo sütunu 56 piksel sabit tutuldu.
- Güncellenebilir paket sayısı üstünde daha belirgin ve kalın gösterildi.
- Diğer menüler ve başlatma betikleri korundu.

Windows üzerinde görünüm doğrulaması ayrıca yapılmalıdır.


---

# RunDows v0.9.24.4 — Kompakt program ve toplu seçim

- Güncelleme tablosunda ayrı Logo sütunu kaldırıldı; simge Program hücresindeki adın önüne taşındı.
- Seç sütunu 54 piksel olarak kaldı; satır numaraları gizli.
- Tek düğme: **Tümünü seç / Seçimi kaldır**. Arama filtresi etkinse yalnızca görünen programlar etkilenir.
- Güncelleme için seçilenlerin toplamı düğmede gösterilmeye devam eder.
- Gerçek logonun bulunamadığı paketlerde mevcut simge yedeği korunur.
- Windows üzerinde uygulama içi görsel test kullanıcı tarafından doğrulanmalıdır.


---

# RunDows v0.9.24

- Güncelleme işlemi artık Güncelleme Merkezi içinde alt panelde görüntülenir; ayrı kuyruk penceresi açılmaz.
- Aşama bazlı tahmini ilerleme yüzdesi (Winget her zaman gerçek byte ilerlemesini yayınlamaz), anlık aşama ve çoklu paketlerde toplam ilerleme gösterilir.
- Yeni sürüm değerleri yeşil ve kalın gösterilir.
- Güncelleme listesindeki her program için bilinen resmi logolar uygulama başlatıldığında arka planda indirilir; eşlemesi olmayan programlarda yanlış marka logosu yerine uygulama içi varsayılan monogram gösterilir. İnternet gerektiren logoların çevrimdışı görünmesi garanti edilemez.
- Önceki BAT/PS1 başlatıcılar korunur.


---

# RunDows 0.9.25 – Otomatik marka simgeleri

- Simple Icons kataloğundan isimleri **tam eşleşen** açık kaynak marka simgelerini arka planda indirip önbelleğe alır.
- Winget araması, güncelleme listesi, Microsoft Store / diğer kaynaklar ve GitHub proje satırları için logo gösterimini otomatik yeniler.
- Kimliği bilinen programlarda mevcut kesin eşlemeler korunur; internet yoksa veya logo doğrulanamıyorsa nötr monogram gösterilir.
- Fuzzy / yaklaşık eşleştirme ve internette rastgele görsel arama yapılmaz. Her program için resmi logo garantisi yoktur.
- GitHub sahip avatarları yazılımın resmi logosu olarak kullanılmaz.
- Yüklenen SVG dosyalarına boyut ve temel içerik kontrolleri uygulanır.


---

# RunDows v0.9.26.1 — Logo görünürlüğü düzeltmesi

- Simple Icons değişen resmî meta veri dosyası adresi (`data/simple-icons.json`) kullanılır.
- Dizinde `slug` alanı bulunmadığında marka başlığından normalleştirilmiş ikon yolu türetilir.
- Yüklü program envanteri için de logo kuyruğu başlatılır.
- İndirilen logolar program kapanıp açılsa da eşleştirme önbelleğinden okunur.
- Kesin eşleşme olmayan programlarda nötr simge kalır; tüm yazılımlara resmî logo garantisi yoktur.


---

# RunDows v0.9.26

- Program Kurucu üç ayrı görünüm: Gerekli Programlar / Bilgisayarımda Yüklü Programlar / Arama Sonuçları.
- İlk gösterilen liste yüklü envanter değil öneri listesi olarak açıkça etiketlenir.
- Yüklü envanter Windows Uninstall kayıtları (HKLM, HKCU, 32/64 bit) ve Microsoft Store/Appx paketleri üzerinden taranır.
- Portatif, kayıt dışı veya erişim engelli uygulamalar listelenmeyebilir.
- Yüklü envanter salt okunurdur; kurulum düğmesi pasifleşir.


---

# RunDows 0.9.27.1

- Yüklü programlar: Tümü, Microsoft Store / Appx ve Store dışı programlar kaynak filtreleri.
- Program Kurucu tablosundaki mükerrer logo sütunu gizlendi, simge yalnızca program adının yanında.
- Kayıtlı masaüstü uygulamalarında Windows Uninstall kaydının DisplayIcon alanı okunup yerel ikon için kullanılır; bulunamazsa doğrulanmış marka simgesi veya nötr simge.
- Appx kaydı her zaman Store üzerinden indirildiği anlamına gelmeyebilir.


---

# RunDows v0.9.27.2 — Sürücü Merkezi
- Aygıt listesi ayrı QDialog yerine Sürücü Merkezi sayfasında.
- Yenile düğmesi, her tamamlanıştan sonra yeniden kullanılabilir.
- PnPUtil ham çıktı baytları Windows OEM kodlamasına göre çözülür; UTF-8 çıktısı da desteklenir.
- Aygıt arama, sorunlu filtre, detay ve destek bağlantıları korunur.
- Gerçek Windows cihazlarında doğrulama gerekir.


---

# RunDows 0.9.27.4

- Yüklü yazılımlar: Tümü / Sistem / Microsoft Store-Appx / Store dışı filtreleri ve her kayıt için açıklayıcı kaynak sınıfı.
- Sınıflandırma, kayıt türünü esas alır; indirme kanalının kesin kanıtı değildir.
- Kayıtlı ve güvenli kaldırma bilgisi bulunan kullanıcı uygulamalarında kullanıcı onayı sonrası kendi kaldırıcısını başlatma; sistem yazılımı engeli.
- Resmî simge bulunamadığında nötr harf simgesini daha yüksek çözünürlükte üretme; mevcut sürücü merkezindeki sayfa içi işlemler korunur.
- Windows ortamında kaldırma ve gerçek simge kalitesi henüz doğrulanmadı. Önce geri yükleme noktası oluşturulması önerilir.


---

# RunDows v0.9.27.5 — Anlaşılır aygıt türleri

- Sürücü Merkezi donanım tablosuna Aygıt türü sütunu eklendi (ses, ekran, ağ, depolama, sistem ve daha fazlası).
- Windows PnP sınıfından anlamlı Türkçe ad üretiliyor; kesin bilgi yoksa bilinmiyor/tahmini yazılıyor.
- Sürücü ayrıntı paneline aygıt türü bilgisi eklendi.
- Tarama, filtreleme ve sayfa içi görünüm korundu.


---

# RunDows v0.9.27.6

- Sürücü paketlerini listeleme: Windows PnPUtil kodlaması ve hata durumları düzeltildi, paketler sayfa içi tabloda gösteriliyor.
- Düşük çözünürlüklü yerel simgeler büyütülerek bulanıklaştırılmıyor; uygun olduğunda SVG ve daha büyük yerel ikon tercih ediliyor.


---

# RunDows 0.9.27

- Yüklü programlarda Tümü, Microsoft Store (Appx), Store dışı programlar sekmeleri.
- Her sekmede sayı ve metin arama filtresi, yeniden tarama gerektirmeyen geçiş.
- Envanterin kaynak kayıt türünü gösterir; Appx kaydı Store üzerinden indirme kanıtı değildir.
