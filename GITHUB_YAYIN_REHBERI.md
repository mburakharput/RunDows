# RunDows — GitHub yayın rehberi

## Depolar
- **Özel kaynak:** https://github.com/mburakharput/RunDows
- **Açık kurulum:** https://github.com/mburakharput/uygulama-guncellemeleri/releases

## Actions limiti doluyken
Bu paketteki `.github/workflows/windows-installer.yml` yalnızca `workflow_dispatch` ile çalışır. `push` veya `tag` ile kendiliğinden tetiklenmez. Kaynak kodun özel repoya yüklenmesi tek başına CI başlatmaz.

## Kaynakları yükleme (bir defalık)
Bu klasörün **içeriğini** (RunDows_v... klasörünü değil) özel `RunDows` deponun kök dizinine koy. `.github/workflows` dizinini de dahil et. `.venv`, `dist`, `build`, `output`, `*.exe` veya kişisel/gizli anahtarları ekleme. GitHub web üzerinden klasör içeriğini yükleyebilir veya git kullanabilirsin.

Örnek:
```powershell
git clone https://github.com/mburakharput/RunDows.git
# Bu paketin içindeki kaynak dosyaları klonlanan RunDows klasörüne kopyala.
cd RunDows
git add .
git commit -m "Prepare RunDows v0.9.28 build and release"
git push origin main
```

## Yayımlama yetkisi (bir defalık)
Özel `RunDows` deposunda **Settings > Secrets and variables > Actions > New repository secret** yolundan `PUBLIC_RELEASE_TOKEN` ekle. Token yalnızca `mburakharput/uygulama-guncellemeleri` deposunun Releases içeriğini yazabilmeli (**Contents: Read and write**). Fine-grained PAT tercih et; tokenı kaynak koda yazma ve sohbette paylaşma. Ortak `GITHUB_TOKEN` özel depodan diğer depoya yazma izni sağlamaz.

## Limit açıldığında
1. `RunDows` > **Actions** > **RunDows | Windows installer -> public releases** > **Run workflow**.
2. `version`: `0.9.28`, `publish`: **false**; önce Windows derleme ve test sonucunu, artifact içindeki EXE'yi doğrula.
3. Programı Windows'ta kurup test et. Gerekirse sürüm numarasını artır.
4. Tekrar çalıştırırken `publish`: **true** yap. Bu sefer EXE ve SHA256SUMS yalnızca herkese açık `uygulama-guncellemeleri` Release sayfasına yüklenir. Özel kod yayımlanmaz.

**Not:** Bir `workflow_dispatch` çalışması bile Actions dakika kotasını tüketir. Limit açılmadan butona basma. CI sonucu ve gerçek kurulum testi henüz doğrulanmadı.
