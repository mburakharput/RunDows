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
