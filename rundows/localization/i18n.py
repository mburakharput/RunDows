"""Runtime Turkish/English translations for RunDows navigation and settings.

Unknown strings remain unchanged rather than displaying misleading translations.
"""
import re

EN = {
    "Ana Sayfa": "Home", "Program Kurucu": "App Installer",
    "Güncelleme Merkezi": "Update Center", "Kurulum Profilleri": "Setup Profiles",
    "Dosya ve Ayarlar": "Files and Settings", "Sürücü Merkezi": "Driver Center",
    "Sistem Araçları": "System Tools", "Kurulum Asistanı": "Setup Assistant",
    "İşlem Geçmişi": "Activity History", "Ayarlar": "Settings",
    "Windows yönetim merkezi": "Windows Management Center",
    "Görünüm ve kayıt alanı tercihleri.": "Appearance and storage preferences.",
    "Görünüm": "Appearance", "Uygulamanın görünümünü seç.": "Choose the application appearance.",
    "☀  Açık tema": "☀  Light theme", "☾  Koyu tema": "☾  Dark theme",
    "Seçimin otomatik kaydedilir ve sonraki açılışta korunur.": "Your selection is saved for the next launch.",
    "Veri klasörünü aç": "Open data folder", "İşlem geçmişini aç": "Open activity history",
    "Dil": "Language", "Türkçe": "Turkish", "Güvenlik": "Security",
    "Riskli işlemlerde kullanıcı onayı": "User approval for sensitive actions",
    "Kayıt dizini": "Data directory", "Program güncellemeleri": "App updates",
    "Kullanıcı tarafından başlatılır": "Started by the user",
    "RunDows güncellemelerini denetle": "Check for RunDows updates",
    "RunDows güncellemeleri yalnızca imza ve dosya bütünlüğü doğrulanırsa kurulabilir.": "Updates can be installed only after signature and file integrity verification.",
    "Aç  →": "Open  →", "Bölüme git  →": "Go to section  →",
    "İlerlemeyi sıfırla": "Reset progress", "İncele  →": "Review  →",
    "İlk tamamlanmamış adımı aç  →": "Open next incomplete step  →",
    "Tüm adımlar işaretlendi ✓": "All steps completed ✓",
    "Windows Kurulum Asistanı": "Windows Setup Assistant",
    "Kurulumun her adımını ilgili menüden tamamla ve ilerlemeni kaydet.": "Complete each step in its section and track your progress.",
    "KONTROL LİSTESİ  •  Adımları tamamladıktan sonra işaretle": "CHECKLIST  •  Check steps after completing them",
    "Her adım ilgili çalışan araca götürür. Tamamlanma işareti manuel onaydır; otomatik sistem değişikliği yapılmaz.": "Each step opens the relevant tool. Completion is confirmed manually; no automatic system changes.",
    "Sistem kontrolü": "System check", "Kurulum profili": "Setup profile",
    "Program kurulumu": "Install apps", "Güncellemeler": "Updates",
    "Dosya ve ayarlar": "Files and settings", "Sürücü kontrolü": "Driver check",
    "Windows ayarları": "Windows settings", "Sonuç ve işlem geçmişi": "Results and history",
    "◐  Tema değiştir": "◐  Change theme",
}


EN.update({
    "Ana Sayfa": "Home",
    "Program kur": "Install apps",
    "Güncellemeleri kontrol et": "Check for updates",
    "Kurulum profili oluştur": "Create setup profile",
    "Dosyaları yedekle": "Back up files",
    "Sürücüleri kontrol et": "Check drivers",
    "Kurulum asistanı": "Setup assistant",
    "RunDows Kontrol Merkezi": "RunDows Control Center",
    "Windows'un hazır, sen de hazırsın.": "Your Windows setup starts here.",
    "Kur. Güncelle. Hazırla.  •  Tüm Windows araçların tek ekranda.": "Install. Update. Prepare. Your Windows tools in one place.",
    "Sistem Bilgileri": "System Information",
    "Hızlı İşlemler": "Quick Actions",
    "Son İşlemler": "Recent Activity",
    "Yüklü programlar": "Installed apps",
    "Bekleyen güncellemeler": "Pending updates",
    "Sürücü taraması": "Driver scan",
    "Son işlem": "Last activity",
    "Windows sürümü": "Windows version",
    "İşlemci": "Processor",
    "Mimari": "Architecture",
    "Bellek": "Memory",
    "Disk": "Disk",
    "Geçmişi yenile": "Refresh history",
    "Görünenleri CSV dışa aktar": "Export visible rows to CSV",
    "Tüm işlem geçmişini aç  →": "View full history  →",
    "Tüm sonuçlar": "All results",
    "Başarılı": "Successful",
    "Başarısız": "Failed",
    "Tarih": "Date",
    "İşlem": "Action",
    "Ayrıntı": "Details",
    "Sonuç": "Result",
    "Kontrol ediliyor…": "Checking…",
    "Bilgi alınamadı": "Unavailable",
    "Henüz kayıt yok": "No records yet",
    "Yalnızca Windows": "Windows only",
    "Hazır": "Ready",
    "↻  Sistem özetini yenile": "↻  Refresh system overview",
    "İşlem geçmişi  →": "Activity history  →",
    "Sistem araçları  →": "System tools  →",
    "↻  Güncellemeleri tara": "↻  Scan updates",
    "Tümünü seç": "Select all",
    "Seçilenleri güncelle": "Update selected",
    "Program filtrele:": "Filter apps:",
    "Program": "App",
    "Paket kimliği": "Package ID",
    "Mevcut sürüm": "Current version",
    "Yeni sürüm": "New version",
    "Seç": "Select",
    "İşlem kayıtlarını ara, filtrele ve CSV olarak dışa aktar.": "Search, filter, and export activity as CSV.",
    "Adımlar yalnızca sen işaretlediğinde tamamlanır.": "Steps complete only when you confirm them.",
    "İlgili işlemleri doğruladıktan sonra işaretle": "Check after verifying the relevant task",
    "Bu adımı tamamladığını onayla; işlemler otomatik başlatılmaz": "Confirm completion; nothing runs automatically",
    "İşlem geçmişini kontrol et; tamamlanmayan işleri not al.": "Review activity and note unfinished tasks.",
    "Sistem raporunu incele; boş disk alanı ve Windows sürümünü doğrula.": "Review system information, free disk space, and Windows version.",
    "Mevcut profili içe aktar veya bir kurulum profili oluştur.": "Import an existing profile or create one.",
    "Profildeki uygulamaları incele ve yalnızca istediklerini kur.": "Review profile apps and install only the ones you choose.",
    "Uygun programları tara ve seçtiğin güncellemeleri onayla.": "Scan apps and approve the updates you select.",
    "Arşiv içeriğini önizle; geri yüklemeden önce dosyaları kontrol et.": "Preview the archive before restoring files.",
    "Donanımı tara, eksikleri incele, uyumlu sürücüleri doğrula.": "Scan hardware, review missing drivers, verify compatibility.",
    "Depolama ve başlangıç uygulamaları tercihlerini gözden geçir.": "Review storage and startup preferences.",
    "Dil / Language": "Language / Dil",
    "Koyu / açık temayı değiştir": "Toggle dark/light theme",
    "Daha yeni bir RunDows sürümü bulunamadı.": "No newer RunDows version was found.",
    "RunDows güncel.": "RunDows is up to date.",
    "Güncelleme kontrolü başarısız": "Update check failed",
    "Güncelleme engellendi": "Update blocked",
    "İndirilen güncelleme bulunamadı.": "Downloaded update not found.",
    "Sıfırla": "Reset",
})

EN.update({
    "Sistem özeti henüz yenilenmedi.": "System overview has not been refreshed yet.",
    "Bilgiler yalnızca görüntülenir; donanım ayarları değiştirilmez.": "Information is read-only; hardware settings are not changed.",
    "Görünüm:": "View:",
    "Tüm kaynaklarda ara": "Search all sources",
    "Bilgisayarımdaki programları listele": "List installed programs",
    "Program adını yazıp Enter’a bas: kaynaklar tek listede gösterilir.": "Enter an app name and press Enter to search across sources.",
    "Sonuçları göster:": "Show results:",
    "Kaynaklar ayrı gösterilir; aynı adlı yazılımlar otomatik olarak eşdeğer kabul edilmez.": "Sources are shown separately; apps with similar names are not assumed to be equivalent.",
    "0 program seçildi": "0 apps selected",
    "Seçimleri temizle": "Clear selections",
    "Seçili programı kaldır": "Uninstall selected app",
    "Seçilen Winget paketlerini kur  →": "Install selected Winget packages  →",
    "Projeyi aç ↗": "Open project ↗",
    "Kaynakta aç ↗": "Open at source ↗",
    "Resmî sayfayı aç ↗": "Open official website ↗",
    "Kurulum başlıyor…": "Starting installation…",
    "Kurulamayan programlar · Resmî indirme sayfaları": "Failed installations · Official download pages",
    "Tarama yapılmadı. Programları görmek için “Güncellemeleri tara” düğmesine bas.": "Not scanned yet. Select Scan updates to check installed apps.",
    "Güncelleme işlemi": "Update process",
    "Henüz işlem başlatılmadı.": "No operation started yet.",
    "Başarısızları yeniden dene": "Retry failed",
    "Ayrıntıları gizle": "Hide details",
    "Kayıtlı profiller listeleniyor…": "Loading saved profiles…",
    "Klasör yedeği oluştur": "Back up folder",
    "Yedeği incele": "Inspect backup",
    "Yedekten geri yükle": "Restore backup",
    "Seçili yedeği incele": "Inspect selected backup",
    "İşlem devam ediyor. Büyük dosyalarda biraz sürebilir.": "Processing. Large files may take longer.",
    "Donanımı tara / yenile": "Scan / refresh hardware",
    "Sürücü paketlerini listele": "List driver packages",
    "Sürücüleri yedekle": "Back up drivers",
    "Yedekleri incele / geri yükle": "Review / restore backups",
    "Donanım ve Aygıtlar": "Hardware and devices",
    "Henüz tarama yapılmadı. “Donanımı tara / yenile” düğmesini kullan.": "No scan yet. Select Scan / refresh hardware.",
    "Seçili aygıtı Catalog’da ara": "Search catalog for selected device",
    "Üretici desteği": "Manufacturer support",
    "Sürücü Paketleri": "Driver packages",
    "Paketleri görüntülemek için “Sürücü paketlerini listele” düğmesini kullan.": "Select List driver packages to view installed packages.",
    "Yerel Sürücü Yedeği • INF İnceleme": "Local driver backup • INF review",
    "“Yedekleri incele / geri yükle” ile bir klasör seç.": "Choose a folder using Review / restore backups.",
    "Seçili INF uyumluluğunu denetle / yükle": "Verify / install selected INF",
    "Sistem raporunu önizle": "Preview system report",
    "İşlem kaydı kontrol ediliyor…": "Checking activity history…",
    "Bu adım için manuel doğrulama gerekir.": "This step requires manual verification.",
    "Henüz ilgili işlem kaydı yok; adımı kontrol et.": "No matching activity yet; review this step.",
    "Windows yönetim merkezi": "Windows Management Center",
    "RunDows dil ayarı": "RunDows language",
    "RunDows arayüz dili Türkçedir.": "RunDows is available in Turkish and English.",
})

EN.update({
"Gerekli program önerileri, bilgisayarındaki gerçek yüklü uygulamalar ve çevrimiçi arama sonuçları ayrı gösterilir.":"Recommended apps, installed software and online search results are shown separately.",
"Gerekli Programlar":"Recommended Apps",
"Bilgisayarımda Yüklü Programlar":"Installed Apps",
"Arama Sonuçları":"Search Results",
"Gerekli Programlar: yeni kurulan Windows için öneriler. Bunlar bilgisayarında yüklü olduğu anlamına gelmez.":"Recommended apps for a fresh Windows installation. This does not mean they are installed.",
"Tümü":"All", "Sistem":"System", "Store dışı":"Non-Store",
"Yüklü uygulamaları yeniden taramadan bu kaynağa göre göster":"Filter installed apps by source without rescanning",
"Program ara...":"Search apps...",
"Tüm kategoriler":"All categories", "İnternet":"Internet", "Medya":"Media", "Araçlar":"Utilities",
"Geliştirme":"Development", "Verimlilik":"Productivity", "Ofis":"Office", "Güvenlik":"Security", "İletişim":"Communication",
"Gerçek kurulum yalnızca Windows üzerinde winget hazırsa ve açık onay verirsen başlar. GitHub ve diğer kaynak sonuçları otomatik kurulmaz.":"Installation starts on Windows only when Winget is available and you explicitly approve. GitHub and other sources are never installed automatically.",
"Programları ve klasör tercihlerini kaydet; yeni Windows kurulumunda yeniden kullan.":"Save app and folder preferences for your next Windows installation.",
"＋ Yeni profil":"＋ New profile", "Düzenle":"Edit", "Klasör ekle":"Add folder", "Sil":"Delete",
"Yüklüleri tara":"Scan installed apps", "İçe aktar":"Import", "Dışa aktar":"Export",
"Kurulum listesine aktar":"Send to install list",
"Profil":"Profile", "Paket":"Package", "Klasör":"Folder", "Dosya":"File",
"Henüz kayıtlı profil yok. Yeni profil oluşturabilirsin.":"No saved profiles. You can create a new profile.",
"Profil yalnızca paket kimlikleri ve klasör YOLLARINI içerir; dosyalar, şifreler ve oturumlar kaydedilmez. Kurulum ancak ayrıca onaylanır.":"Profiles contain only package IDs and folder paths; files, passwords and sessions are not saved. Installation still requires separate confirmation.",
"Windows yönetim sayfalarına güvenli erişim ve salt okunur sistem raporları.":"Safe links to Windows settings and read-only system reports.",
"Başlangıç":"Startup", "Depolama":"Storage", "Windows hakkında":"About Windows",
"JSON raporu kaydet":"Save JSON report",
"Winget ile güncellemeleri tara, filtrele ve seçerek yükle.":"Scan for Winget updates, filter and install selected updates.",
"Program adı veya paket kimliği...":"App name or package ID...",
"Program adı veya paket kimliği…":"App name or package ID...",
"İşlem veya ayrıntıda ara…":"Search actions or details…",
"Program adı":"App name", "Yayıncı":"Publisher", "Kaynak / Bağlantı":"Source / Link",
"Paket kimliği / Sürüm":"Package ID / Version",
"Paket yöneticisi · kurulum onaylı":"Package manager · approval required",
"25 kayıt gösteriliyor":"25 records shown",
"Öneri listesi bilgisayarındaki yüklü program listesi değildir. Yüklüleri görmek için üstten ilgili görünümü seç.":"Recommendations are not a list of installed apps. Choose the installed apps view to see them.",
"Gerçek kurulum yalnızca Windows üzerinde winget hazırsa ve açık onay verirsen başlar. GitHub ve diğer kaynak sonuçları otomatik kurulmaz.":"Installation requires Windows, Winget and your explicit approval. Other sources will not install automatically.",
})

EN.update({
"Winget durumunu denetle":"Check Winget status",
"Bu öneri listesi bilgisayarındaki yüklü program listesi değildir. Yüklüleri görmek için üstten ilgili görünümü seç.":"This recommendation list is not your installed app list. Select the installed apps view above.",
"Yedek arşivlerini görüntüle, doğrula ve güvenli biçimde geri yükle.":"Browse and verify backups, then restore them safely.",
"Yedekleri listele":"List backups",
"Arşivdeki tüm yollar önceden denetlenir. Mevcut dosyaların üzerine yazılmaz. Yalnızca seçtiğin kaynak ve hedefler kullanılır.":"All archive paths are validated. Existing files are not overwritten. Only your selected source and destination are used.",
"Yalnızca sorunlu aygıtlar":"Problem devices only",
"Aygıt adı, üretici veya donanım kimliği ara...":"Search device name, manufacturer or hardware ID...",
"Aygıt":"Device", "Aygıt türü":"Device type", "Üretici":"Manufacturer", "Durum":"Status", "Windows sınıfı":"Windows class",
"Aygıt seçildiğinde bilgileri burada gösterilir.":"Device details will appear here when selected.",
"Yeni profil":"New profile", "Profil adı:":"Profile name:",
"Profil adını değiştir":"Rename profile",
"Paketleri düzenle":"Edit packages",
"Paket kimlikleri (her satıra bir tane):":"Package IDs (one per line):",
"Tamamlandı":"Completed", "Tarandı":"Scanned",
"Sürücü paketleri taraması":"Driver package scan",
"Paket yöneticisi · kurulum onaylı":"Package manager · installation requires confirmation",
"İşlem geçmişi":"Activity history",
"İşlem kaydı kontrol ediliyor…":"Checking activity log…",
"Seçilenleri güncelle":"Update selected",
"Tümünü seç":"Select all",
"Seçimi kaldır":"Clear selection",
"Sistem kontrolü":"System check",
"Kurulum profili":"Setup profile",
"Program kurulumu":"App installation",
"Güncellemeler":"Updates",
"Dosya ve ayarlar":"Files and settings",
"Sürücü kontrolü":"Driver check",
"Windows ayarları":"Windows settings",
"Sonuç ve işlem geçmişi":"Results and activity",
})

EN.update({
    "Tarandı": "Scanned",
    "Tamamlandı": "Completed",
    "Sürücü envanteri": "Driver inventory",
    "Donanım taraması": "Hardware scan",
    "Paket yöneticisi · kurulum onaylı": "Package manager · confirmation required",
    "0 kurulabilir Winget paketi seçildi": "0 installable Winget packages selected",
    "İçe aktarılan profilde katalog dışı paketler varsa seçili sayısına dahildir; kurulumdan önce tüm kimlikler onay ekranında listelenir.": "Packages imported from outside the catalog count toward the selection; all package IDs are shown for approval before installation.",
})

EN.update({
    "Sistem / anakart": "System / motherboard",
    "Sorunlu": "Problem",
    "Bilinmiyor": "Unknown",
    "Winget tarafından listelenen güncelleme bulunamadı.": "No updates were reported by Winget.",
    "Sorunlu aygıtlar listenin başında": "Devices with issues are listed first",
})

EN.update({
    "Donanımı, yüklü sürücü paketlerini ve yedeklerini aynı sayfada incele.": "Review hardware, installed driver packages and backups in one place.",
    "Aygıt seçildiğinde bilgileri burada gösterilir.": "Device details appear here when a device is selected.",
    "Paket yöneticisi · kurulum onaylı": "Package manager · installation requires approval",
    "Microsoft Store · mağaza kaynağı": "Microsoft Store · store source",
    "Topluluk paket yöneticisi · dış bağlantı": "Community package manager · external link",
    "GitHub projesi · yayıncı doğrulanmadı": "GitHub project · publisher unverified",
    "Dış kaynak · doğrulanmadı": "External source · unverified",
})

EN.update({"Son kontrol: ": "Last checked: ", " · Sistem, disk, Winget ve işlem geçmişi yenilendi.": " · System, disk, Winget and activity history refreshed."})

EN.update({
    "Aygıt türü": "Device type",
    "Aygıt": "Device",
    "Aygıt örnek kimliği": "Device instance ID",
    "Donanım kimlikleri": "Hardware IDs",
    "Üretici": "Manufacturer",
    "Sınıf": "Class",
    "Durum": "Status",
    "Sorun": "Problem",
    "Sürücü": "Driver",
    "Sürüm": "Version",
    "Tarih": "Date",
})

EN.update({"İşlem devam ediyor": "Operation in progress", "Devam eden işlemler bitmeden RunDows kapatılamaz. İşlem tamamlanınca tekrar deneyin.": "RunDows cannot close while an operation is running. Try again when it finishes."})

EN.update({
    "Güncelleme kontrolü başarısız": "Update check failed",
    "Güncelleme engellendi": "Update blocked",
    "Kurulum engellendi: ": "Installation blocked: ",
    "Kurulum başlatılamadı: ": "Installer could not be launched: ",
})

EN.update({
    "Bir sürücü işlemi hâlâ devam ediyor.": "A driver operation is still running.",
    "PnPUtil çıktı verdi fakat paket tablosu ayrıştırılamadı; ham çıktıyı inceleyebilirsin.": "PnPUtil returned output, but driver packages could not be parsed. Review the raw output.",
    "Sürücü paketleri taraması": "Driver package scan",
    "Sürücü yedeği": "Driver backup",
    " devam ediyor…": " in progress…",
    " tamamlandı.": " completed.",
    " başarısız: ": " failed: ",
    "Aygıt taraması başarısız: ": "Device scan failed: ",
})

EN.update({
    "SONUÇ: ": "RESULT: ",
    "Bazı paketler başarısız": "Some packages failed",
    "Güncelleme tamamlandı; işlem sonlanınca liste yeniden taranacak…": "Update finished; the list will be rescanned after the task ends…",
    "drivers": "Drivers", "devices": "Devices", "backup": "Backup",
    "restore": "Restore", "upgrade": "Upgrade", "install": "Installation",
})

EN.update({"Kurulamayan paketler: ": "Failed packages: ", "Kurulamayan programlar · Resmî indirme sayfaları": "Failed installations · Official download pages", "Kurulamayan paketler için resmî indirme bağlantıları sunuldu. İndirme ve kurulum otomatik başlatılmaz.": "Official download links are available for failed packages. Downloads and installation will not start automatically."})

EN.update({
    "Donanım taraması devam ediyor…": "Hardware scan is in progress…",
    "Windows aygıtları arka planda yeniden taranıyor…": "Windows devices are being rescanned in the background…",
    "Aranıyor · aşama tahmini": "Searching · estimated stage",
    " · aşama tahmini": " · estimated stage",
    "Durdurma isteği gönderildi…": "Stop request sent…",
    "Windows bu aygıt için bir sorun bildirdi. Ayrıntıları görmek için satırı seçin.": "Windows reported a problem with this device. Select its row for details.",
})

def translate(text, language="tr"):
    if language != "en":
        return text
    if text in EN:
        return EN[text]
    match=re.fullmatch(r"(\d+) sonuç · (\d+) aynı adla farklı kaynak eşleşmesi\. Kaynak kimlikleri korunur; güvenlik veya sürüm eşitliği garanti edilmez\.",text)
    if match:
        return f"{match.group(1)} results · {match.group(2)} cross-source name matches. Source identities are preserved; security or version equivalence is not guaranteed."
    match=re.fullmatch(r"(\d+) kurulabilir Winget paketi seçildi",text)
    if match:
        return f"{match.group(1)} installable Winget packages selected"
    match=re.fullmatch(r"(\d+) başarılı / (\d+) başarısız",text)
    if match:
        return f"{match.group(1)} successful / {match.group(2)} failed"
    match=re.fullmatch(r"(\d+) aygıt incelendi\.",text)
    if match:
        return f"{match.group(1)} devices inspected."
    if text.startswith("Sürücü envanteri · "):
        return text.replace("Sürücü envanteri · ","Driver inventory · ",1)
    if text.startswith("Donanım taraması · "):
        return text.replace("Donanım taraması · ","Hardware scan · ",1)
    stripped=text.strip()
    numbered=re.fullmatch(r"(\d{2})(\s+)(.+)",stripped)
    if numbered and numbered.group(3) in EN:
        return numbered.group(1)+numbered.group(2)+EN[numbered.group(3)]
    if stripped in EN:
        return text[:len(text)-len(text.lstrip())]+EN[stripped]+text[len(text.rstrip()):]
    if stripped.endswith(" kayıt gösteriliyor") and stripped.split(" ",1)[0].isdigit():
        return stripped.replace(" kayıt gösteriliyor"," records shown")
    if " aygıt gösteriliyor · " in stripped and " sorunlu · Toplam " in stripped:
        return stripped.replace(" aygıt gösteriliyor · "," devices shown · ").replace(" sorunlu · Toplam "," with issues · Total ").replace("Sorunlu aygıtlar listenin başında","Devices with issues are listed first")
    if stripped.endswith(" aygıt incelendi.") and stripped.split(" ",1)[0].isdigit():
        return stripped.replace(" aygıt incelendi."," devices inspected.")
    if stripped.endswith(" güncellenebilir paket bulundu.") and stripped.split(" ",1)[0].isdigit():
        return stripped.replace(" güncellenebilir paket bulundu."," upgradable packages found.")
    if stripped.startswith("Seçilenleri güncelle ("):
        return stripped.replace("Seçilenleri güncelle (","Update selected (")
    if text.startswith("İşlem geçmişinde ") and " ilgili kayıt var;" in text:
        return text.replace("İşlem geçmişinde ", "Activity history: ").replace(" ilgili kayıt var; tamamlanmayı sen onaylarsın.", " matching records; you confirm completion.")
    if text.endswith(" adım tamamlandı") and "/" in text:
        return text.replace(" adım tamamlandı", " steps completed")
    return text
