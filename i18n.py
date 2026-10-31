"""Runtime Turkish/English translations for RunDows navigation and settings.

Unknown strings remain unchanged rather than displaying misleading translations.
"""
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

def translate(text, language="tr"):
    if language != "en":
        return text
    if text in EN:
        return EN[text]
    if text.endswith(" adım tamamlandı") and "/" in text:
        return text.replace(" adım tamamlandı", " steps completed")
    return text
