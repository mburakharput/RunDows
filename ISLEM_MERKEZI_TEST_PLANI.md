# RunDows 0.9.32 — İşlem Merkezi manuel test planı

> Geliştirme aşaması. Yeni EXE hazırlama ve yayın için bütün regresyon testleri ve gerçek Windows testleri tamamlanmalıdır.

## Otomatik kontroller
- `py -3 -m py_compile main.py operation_center.py cleanup_utils.py`
- `py -3 -m pytest -q tests/test_operation_center_v0932.py tests/test_operation_wiring_v0932.py`
- `py -3 -m pytest -q tests`

## Windows üzerinde manuel kontroller
- [ ] Koyu ve açık temada Ana Sayfa > İşlem Merkezi görünümünü ve uzun kayıt adlarını kontrol et.
- [ ] Teknik ayrıntıları göster seçeneğini aç/kapat; gizli iken sade özet görünmeli.
- [ ] Geçerli bir Winget kurulumunu başlat; işlem satırı, aşama, yaklaşık ilerleme ve başarı sonucu görünmeli.
- [ ] Kurulum sırasında güvenli iptal isteği gönder; mevcut worker iptali devam etmeli ve sonunda iptal durumu yazılmalı.
- [ ] Winget kurulum hatasını kontrollü üret; uygulama kapanmamalı, hata ve exit code (mevcut worker çıktısında varsa) görülmeli.
- [ ] Güncelleme taraması ve uygun bir paket güncellemesini çalıştır; ilerleme, sonuç ve önceki akışların çalıştığını doğrula.
- [ ] Güncelleme iptalini ve başarısız güncellemeyi sınayıp hata bilgisinin korunduğunu doğrula.
- [ ] Kaldırma işlemi başlat; yalnızca harici kaldırıcının başlatıldığı gösterilmeli, bitiş başarıyla doğrulanmış gibi sunulmamalı.
- [ ] Sürücü Merkezi'nde salt-okunur tarama ve desteklenen sürücü görevlerini çalıştır; sonuç ve hataları izle.
- [ ] Aynı oturumda birden fazla işlem başlatıldığında işlem satırlarının birbirinden bağımsız görüntülendiğini doğrula.
- [ ] Teknik kayıtta örnek `token=DEMO_SECRET` gibi sahte veri kullanarak maskelenmesini, kopyalamayı ve TXT dışa aktarmayı denetle. Gerçek anahtar kullanma.
- [ ] Salt RunDows'a ait `temp-downloads` klasörünü kullanarak başarılı işlem sonrası temizliği ve başarısız/iptal edilmiş işlem sonrası korumayı denetle.
- [ ] Kullanıcının İndirilenler klasörüne ve Winget/Windows ortak önbelleğine dokunulmadığını doğrula.
- [ ] İşlem sürerken uygulamayı kapatmayı dene; mevcut QThread güvenli kapanış koruması çalışmalı.
- [ ] İşlem bitiminde uygulamayı kapat/aç; önceki tüm mevcut işlevlerin çalıştığını kontrol et.

## Sınırlar
- İşlem Merkezi işlemleri gösterir; bağımsız otomatik görev zamanlayıcısı ya da yeni komut çalıştırıcısı değildir.
- Harici kaldırıcıların tam bitiş durumunu güvenilir biçimde izlemek her kaldırıcı için mümkün değildir; arayüz yalnızca başlatıldığını belirtir.
- Sürücü görevlerinin tümü iptal edilebilir değildir; Windows işlemleri zorla sonlandırılmaz.
- Kayıt maskesi savunma katmanıdır. Olası yeni hassas veri biçimleri için ayrıca güvenlik incelemesi gerekir.
- Gerçek Windows/winget kurulum ve sürücü entegrasyonu testleri yalnızca kullanıcı ortamında doğrulanabilir.

## Kuyruk ek testleri (0.9.32)
- [ ] Kurulum sürerken güncelleme başlat; ikinci görev sırada görünmeli, ilk QThread bittikten sonra başlamalı.
- [ ] Güncelleme sürerken sürücü işlemi başlat; sıradaki görev ilk görev tamamlanmadan çalışmamalı.
- [ ] Kuyrukta bekleyen kurulum veya güncellemeyi iptal et; Winget komutu çalıştırılmadan iptal sonucu görünmeli.
- [ ] Çalışan görev için iptal istendiğinde `İptal isteniyor` durumunu, worker sonucu geldiğinde nihai sonucu kontrol et.
- [ ] Kuyruğun üç işlemle FIFO sırayı koruduğunu ve ana pencerenin duyarlı kaldığını doğrula.
- [ ] Harici kaldırıcıların çalışma süresi kontrolümüzde değildir; bunlar şimdilik yalnızca başlatıldı olarak görünür ve otomatik seri kuyruk içine alınmaz.
- [ ] Salt-okunur cihaz taraması gibi diğer arka plan görevleri henüz bu yürütme kuyruğuna bağlı değildir; genişletme öncesi ayrı güvenlik incelemesi gerekir.

## Windows 0.9.32 güvenli kabul testi — işlem merkezi

Bu bölüm gerçek bilgisayarda uygulanacak manuel kabul kontrolleridir. Otomatik pytest başarısı, gerçek Winget işleminin doğrulandığı anlamına gelmez. Herhangi bir kaldırma, sürücü değiştirme veya yeniden başlatma otomatik denenmez.

### 1. Ön koşullar (salt okunur)
- [ ] Yedekleme veya geri yükleme noktası ihtiyacını değerlendir; açık belgeler üzerinde çalışırken program kapatmayı gerektiren testleri ertele.
- [ ] Uygulamanın **geliştirme kopyasını** aç; yayımlanmış kurulumun üzerine yazma.
- [ ] PowerShell içinde salt-okunur `winget --version` ve `winget list` komutlarıyla Winget'in kullanılabilirliğini kontrol et.
- [ ] Gerekirse bir test paketi seçerken sistem bileşenleri ve sürücüler yerine önemsiz/kullanılmayan bir kullanıcı uygulamasını tercih et; herhangi bir kurulumu yalnızca açık kullanıcı onayıyla başlat.

### 2. İşlem Merkezi görünümü (sistem değiştirmez)
- [ ] İşlem sayıları ve durum filtresinin boş listede ve yeni işlem kaydında doğru güncellendiğini kontrol et.
- [ ] Devam eden, sıradaki, başarılı, başarısız, iptal ve harici başlatıldı sayılarının **birbirinden ayrı** tutulduğunu doğrula.
- [ ] Filtreyle gizlenen seçili işlem, yeniden Tümü seçildiğinde korunmalı; olmayan kayıt yanlışlıkla seçilmemeli.
- [ ] Bekleyen işlemin ilerlemesi yüzde tahmini yerine `—` olarak gösterilmeli.
- [ ] Uzun adlar üzerine gelindiğinde tam metin, teknik kayıtlarda iki dilde başlıklar ve çıkış kodu görünmeli.
- [ ] Teknik kayıt çıktısında yalnızca sahte örnek `token=DEMO_SECRET` kullan; kopyalama ve TXT dışa aktarmada ham sır görünmemeli.

### 3. Gerçek program işlemleri (kullanıcı onayı gerekir)
- [ ] Seçilen düşük riskli test uygulamasının varlığını Winget listesiyle doğrula; yalnızca **uygun güncelleme/kurulum varsa** uygulama üzerinden bir işlem başlat.
- [ ] Başlamadan önce RunDows'un mevcut onay penceresini gösterdiğini doğrula. Vazgeçmek mümkün olmalı.
- [ ] İşlem sırasında tablo, aşama, yaklaşık yüzde, iptal ve teknik kayıt görünümünü izle; sistemin gerçek kurulum yüzdesiyle yaklaşık değerleri karıştırma.
- [ ] İşlem sonrasında Winget ile sonucu ayrı olarak doğrula; yalnızca İşlem Merkezi'nde başarı yazması yeterli değildir.
- [ ] Başarısız işlem için yeniden deneme gerekiyorsa önce güncelleme listesini tekrar tara; aynı paket ikinci kez kuyruğa girmemeli.
- [ ] İşlemler sırasında Windows'un genel İndirilenler klasörü, Winget önbelleği ve sürücüler temizlenmemeli/değiştirilmemeli.

### 4. Ertelenen riskli senaryolar
- [ ] Sürücü yükleme/kaldırma, sistem bileşeni kaldırma, zorla işlem sonlandırma veya gerçek indirme iptali gibi riskli testler uygun test bilgisayarı/sanal makine sağlanana kadar ertelensin.
- [ ] Harici kaldırıcı açıldığı bilgisi, kaldırmanın tamamlandığı şeklinde yorumlanmasın.
- [ ] Her gerçek işlem sonucu tarih, uygulama/sürüm, beklenen/gerçek sonuç ve maskelenmiş teknik kayıtla kaydedilsin.

### 5. Yayın eşiği
- [ ] Tam regresyon paketi Windows'ta hata ve QThread yaşam döngüsü uyarısı olmadan tekrarlandı.
- [ ] Temel görsel testler koyu/açık tema ve Türkçe/İngilizce için tamamlandı.
- [ ] En az bir **onaylı gerçek Winget işlem akışı** ayrıca doğrulandı; sürücü işlemleri çalıştırılmadıysa bu açıkça belirtildi.
- [ ] Paketleme, imza, güncelleme ve yeni sürüm yayımlama ayrı kullanıcı isteğine kadar başlatılmadı.
