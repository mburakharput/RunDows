"""Application-wide constants and curated catalog data."""

import re

APP_VERSION = '0.9.31'

MENU = [
    ('house', 'Ana Sayfa'), ('package', 'Program Kurucu'), ('refresh', 'Güncelleme Merkezi'),
    ('layers', 'Kurulum Profilleri'), ('folder', 'Dosya ve Ayarlar'),
    ('cpu', 'Sürücü Merkezi'), ('wrench', 'Sistem Araçları'),
    ('checklist', 'Kurulum Asistanı'), ('history', 'İşlem Geçmişi'), ('settings', 'Ayarlar'),
]

OFFICIAL_DOWNLOADS = [
    ('Intel Driver & Support Assistant', 'Intel', 'https://www.intel.com/content/www/us/en/support/detect.html', 'Araçlar'),
    ('AMD Sürücü Destek', 'AMD', 'https://www.amd.com/en/support.html', 'Araçlar'),
    ('NVIDIA Yazılımları', 'NVIDIA', 'https://www.nvidia.com/en-us/software/', 'Araçlar'),
]

WINGET_FALLBACK_PAGES = {
    'Google.Chrome': 'https://www.google.com/chrome/',
    'Mozilla.Firefox': 'https://www.mozilla.org/firefox/new/',
    'Microsoft.Edge': 'https://www.microsoft.com/edge/download',
    'VideoLAN.VLC': 'https://www.videolan.org/vlc/download-windows.html',
    '7zip.7zip': 'https://www.7-zip.org/download.html',
    'RARLab.WinRAR': 'https://www.rarlab.com/download.htm',
    'Microsoft.VisualStudioCode': 'https://code.visualstudio.com/download',
    'Git.Git': 'https://git-scm.com/downloads/win',
    'Notepad++.Notepad++': 'https://notepad-plus-plus.org/downloads/',
    'GIMP.GIMP': 'https://www.gimp.org/downloads/',
    'OBSProject.OBSStudio': 'https://obsproject.com/download',
    'Microsoft.PowerToys': 'https://learn.microsoft.com/windows/powertoys/install',
    'voidtools.Everything': 'https://www.voidtools.com/downloads/',
    'ShareX.ShareX': 'https://getsharex.com/',
    'SumatraPDF.SumatraPDF': 'https://www.sumatrapdfreader.org/download-free-pdf-viewer',
    'TheDocumentFoundation.LibreOffice': 'https://www.libreoffice.org/download/download-libreoffice/',
    'KeePassXCTeam.KeePassXC': 'https://keepassxc.org/download/',
    'Bitwarden.Bitwarden': 'https://bitwarden.com/download/',
    'Brave.Brave': 'https://brave.com/download/',
    'Telegram.TelegramDesktop': 'https://desktop.telegram.org/',
    'Zoom.Zoom': 'https://zoom.us/download',
    'Audacity.Audacity': 'https://www.audacityteam.org/download/',
    'HandBrake.HandBrake': 'https://handbrake.fr/downloads.php',
}

CATALOG = [
    ('Google Chrome', 'Google', 'Google.Chrome', 'İnternet'),
    ('Mozilla Firefox', 'Mozilla', 'Mozilla.Firefox', 'İnternet'),
    ('Microsoft Edge', 'Microsoft', 'Microsoft.Edge', 'İnternet'),
    ('VLC Media Player', 'VideoLAN', 'VideoLAN.VLC', 'Medya'),
    ('7-Zip', 'Igor Pavlov', '7zip.7zip', 'Araçlar'),
    ('WinRAR', 'win.rar GmbH', 'RARLab.WinRAR', 'Araçlar'),
    ('Visual Studio Code', 'Microsoft', 'Microsoft.VisualStudioCode', 'Geliştirme'),
    ('Git', 'Git Project', 'Git.Git', 'Geliştirme'),
    ('Notepad++', 'Notepad++', 'Notepad++.Notepad++', 'Araçlar'),
    ('GIMP', 'GIMP', 'GIMP.GIMP', 'Medya'),
    ('OBS Studio', 'OBS Project', 'OBSProject.OBSStudio', 'Medya'),
    ('Microsoft PowerToys', 'Microsoft', 'Microsoft.PowerToys', 'Verimlilik'),
    ('Everything', 'voidtools', 'voidtools.Everything', 'Verimlilik'),
    ('ShareX', 'ShareX Team', 'ShareX.ShareX', 'Verimlilik'),
    ('SumatraPDF', 'SumatraPDF', 'SumatraPDF.SumatraPDF', 'Ofis'),
    ('LibreOffice', 'The Document Foundation', 'TheDocumentFoundation.LibreOffice', 'Ofis'),
    ('KeePassXC', 'KeePassXC Team', 'KeePassXCTeam.KeePassXC', 'Güvenlik'),
    ('Bitwarden', 'Bitwarden', 'Bitwarden.Bitwarden', 'Güvenlik'),
    ('Brave', 'Brave Software', 'Brave.Brave', 'İnternet'),
    ('Telegram Desktop', 'Telegram', 'Telegram.TelegramDesktop', 'İletişim'),
    ('Zoom Workplace', 'Zoom', 'Zoom.Zoom', 'İletişim'),
    ('Audacity', 'Audacity', 'Audacity.Audacity', 'Medya'),
    ('HandBrake', 'HandBrake', 'HandBrake.HandBrake', 'Medya'),
]

ICON_META = {
    'Google.Chrome': ('googlechrome', '#4285F4'),
    'Mozilla.Firefox': ('firefoxbrowser', '#FF7139'),
    'Microsoft.Edge': ('microsoftedge', '#18A5DA'),
    'VideoLAN.VLC': ('vlcmediaplayer', '#FF8800'),
    '7zip.7zip': ('7zip', '#2C2C2C'),
    'RARLab.WinRAR': ('winrar', '#D2323D'),
    'Microsoft.VisualStudioCode': ('visualstudiocode', '#24A9E8'),
    'Git.Git': ('git', '#F05032'),
    'Notepad++.Notepad++': ('notepadplusplus', '#79B644'),
    'GIMP.GIMP': ('gimp', '#8C8073'),
    'OBSProject.OBSStudio': ('obsstudio', '#9C8CC0'),
}

CARD_ICONS = {
    'Yüklü programlar': ('package', '#18baff'),
    'Güncelleme bekleyen': ('refresh', '#ffb12a'),
    'Sistem durumu': ('cpu', '#18d6ac'),
    'Son yedek': ('folder', '#a889ff'),
    'Program kur': ('package', '#1bbdff'),
    'Güncellemeleri kontrol et': ('refresh', '#21dfb6'),
    'Kurulum profili oluştur': ('layers', '#b995ff'),
    'Dosyaları yedekle': ('folder', '#ffcc4c'),
    'Sürücüleri kontrol et': ('cpu', '#24d0f4'),
    'Kurulum asistanı': ('checklist', '#64a8ff'),
}

PKG = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._+\-]{1,180}$')
