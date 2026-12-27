"""RunDows 0.9.31 — Windows installation and management center."""
import json
from rundows.localization.i18n import translate
from rundows.services.system import detailed_system_report, formatted_system_report, home_system_summary, home_drive_summary, cpu_model_summary, windows_cpu_name
from rundows.operations.feedback import operation_result, safe_failure_detail, installer_error_hint
from rundows.operations.upgrade_feedback import upgrade_event, format_upgrade_event, visible_download_progress
from rundows.operations.center import OperationCenter, redact, state_label
from rundows.operations.queue import OperationQueue
from rundows.utils.device import format_device_details
import csv
import zipfile
import re
import urllib.request
import urllib.parse
from datetime import datetime
from rundows.utils.cleanup import clear_owned_downloads
from rundows.utils.logo import index_lookup, read_index, fetch_icon, normalized
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from rundows.services.drivers import catalog_search_url, manufacturer_support, official_source_for_device, WINDOWS_UPDATE_URI
from rundows.services.drivers import list_backup_infs, inspect_inf, match_connected_hardware, signature_status, install_matched_inf
from rundows.services.drivers import inspect_candidate
from rundows.services.drivers.workflow import backup_then_install
from rundows.services.drivers import windows_update_driver_candidates, windows_update_all_driver_candidates
from rundows.services.drivers import install_confirmed_wua_driver, install_confirmed_wua_batch, check_update_request
from rundows.services.packages import SEARCH_PROVIDERS, SOURCE_GROUPS, providers_in_group, discovery_url, is_external_unverified
from rundows.services import installed_program_inventory, safe_backup, restore_backup, system_report, read_profile, write_profile, export_drivers, driver_inventory, device_inventory, device_type_label, list_installed_packages, save_event, load_events, select_safe_paths, list_profiles, inspect_backup, list_backups

from PySide6.QtCore import Qt, QSize, QThread, Signal, QUrl, QSettings
from PySide6.QtGui import QIcon, QFont, QColor, QPixmap, QDesktopServices, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QGraphicsDropShadowEffect, QStackedWidget, QScrollArea, QGridLayout,
    QLineEdit, QCheckBox, QComboBox as QtComboBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox as QtMessageBox, QFileDialog, QProgressBar, QDialog, QTextEdit, QInputDialog, QWizard, QWizardPage, QRadioButton, QListView, QToolButton
)

APP_VERSION = "0.9.31"
BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
ICON = BASE / "assets" / "rundows.svg"
USER_DIR = Path(os.getenv("APPDATA") or Path.home()) / "RunDows"
LOGOS = USER_DIR / "icons"
ASSET_ICONS = BASE / "assets" / "programs"
RESOLVED_LOGOS = {}  # (source, package ID) -> cached SVG path
MENU = [
    ("house", "Ana Sayfa"), ("package", "Program Kurucu"), ("refresh", "Güncelleme Merkezi"),
    ("layers", "Kurulum Profilleri"), ("folder", "Dosya ve Ayarlar"),
    ("cpu", "Sürücü Merkezi"), ("wrench", "Sistem Araçları"),
    ("checklist", "Kurulum Asistanı"), ("history", "İşlem Geçmişi"), ("settings", "Ayarlar"),
]
# Curated publisher pages only; these entries are links, never installation commands.
# Only programs without a known package entry in the curated Winget catalog.
# Manual links never download or execute installers automatically.
OFFICIAL_DOWNLOADS = [
    ('Intel Driver & Support Assistant','Intel','https://www.intel.com/content/www/us/en/support/detect.html','Araçlar'),
    ('AMD Sürücü Destek','AMD','https://www.amd.com/en/support.html','Araçlar'),
    ('NVIDIA Yazılımları','NVIDIA','https://www.nvidia.com/en-us/software/','Araçlar'),
]

# Official links are shown only when the matching Winget installation fails.
WINGET_FALLBACK_PAGES = {
    'Google.Chrome':'https://www.google.com/chrome/',
    'Mozilla.Firefox':'https://www.mozilla.org/firefox/new/',
    'Microsoft.Edge':'https://www.microsoft.com/edge/download',
    'VideoLAN.VLC':'https://www.videolan.org/vlc/download-windows.html',
    '7zip.7zip':'https://www.7-zip.org/download.html',
    'RARLab.WinRAR':'https://www.rarlab.com/download.htm',
    'Microsoft.VisualStudioCode':'https://code.visualstudio.com/download',
    'Git.Git':'https://git-scm.com/downloads/win',
    'Notepad++.Notepad++':'https://notepad-plus-plus.org/downloads/',
    'GIMP.GIMP':'https://www.gimp.org/downloads/',
    'OBSProject.OBSStudio':'https://obsproject.com/download',
    'Microsoft.PowerToys':'https://learn.microsoft.com/windows/powertoys/install',
    'voidtools.Everything':'https://www.voidtools.com/downloads/',
    'ShareX.ShareX':'https://getsharex.com/',
    'SumatraPDF.SumatraPDF':'https://www.sumatrapdfreader.org/download-free-pdf-viewer',
    'TheDocumentFoundation.LibreOffice':'https://www.libreoffice.org/download/download-libreoffice/',
    'KeePassXCTeam.KeePassXC':'https://keepassxc.org/download/',
    'Bitwarden.Bitwarden':'https://bitwarden.com/download/',
    'Brave.Brave':'https://brave.com/download/',
    'Telegram.TelegramDesktop':'https://desktop.telegram.org/',
    'Zoom.Zoom':'https://zoom.us/download',
    'Audacity.Audacity':'https://www.audacityteam.org/download/',
    'HandBrake.HandBrake':'https://handbrake.fr/downloads.php',
}

# Catalog entries are exact winget IDs; app installation always requires confirmation.
CATALOG = [
    ("Google Chrome", "Google", "Google.Chrome", "İnternet"),
    ("Mozilla Firefox", "Mozilla", "Mozilla.Firefox", "İnternet"),
    ("Microsoft Edge", "Microsoft", "Microsoft.Edge", "İnternet"),
    ("VLC Media Player", "VideoLAN", "VideoLAN.VLC", "Medya"),
    ("7-Zip", "Igor Pavlov", "7zip.7zip", "Araçlar"),
    ("WinRAR", "win.rar GmbH", "RARLab.WinRAR", "Araçlar"),
    ("Visual Studio Code", "Microsoft", "Microsoft.VisualStudioCode", "Geliştirme"),
    ("Git", "Git Project", "Git.Git", "Geliştirme"),
    ("Notepad++", "Notepad++", "Notepad++.Notepad++", "Araçlar"),
    ("GIMP", "GIMP", "GIMP.GIMP", "Medya"),
    ("OBS Studio", "OBS Project", "OBSProject.OBSStudio", "Medya"),
    ("Microsoft PowerToys", "Microsoft", "Microsoft.PowerToys", "Verimlilik"),
    ("Everything", "voidtools", "voidtools.Everything", "Verimlilik"),
    ("ShareX", "ShareX Team", "ShareX.ShareX", "Verimlilik"),
    ("SumatraPDF", "SumatraPDF", "SumatraPDF.SumatraPDF", "Ofis"),
    ("LibreOffice", "The Document Foundation", "TheDocumentFoundation.LibreOffice", "Ofis"),
    ("KeePassXC", "KeePassXC Team", "KeePassXCTeam.KeePassXC", "Güvenlik"),
    ("Bitwarden", "Bitwarden", "Bitwarden.Bitwarden", "Güvenlik"),
    ("Brave", "Brave Software", "Brave.Brave", "İnternet"),
    ("Telegram Desktop", "Telegram", "Telegram.TelegramDesktop", "İletişim"),
    ("Zoom Workplace", "Zoom", "Zoom.Zoom", "İletişim"),
    ("Audacity", "Audacity", "Audacity.Audacity", "Medya"),
    ("HandBrake", "HandBrake", "HandBrake.HandBrake", "Medya"),
]

# A curated set of icon identifiers from the Simple Icons open-source collection.
# Assets are fetched only on explicit user request; vendor marks retain their owners.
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

def icon_for(pid, source="winget"):
    resolved=RESOLVED_LOGOS.get((source, pid))
    if resolved and Path(resolved).is_file(): return QIcon(str(resolved))
    slug = ICON_META.get(pid, ('', ''))[0]
    if not slug: return QIcon()
    for folder in (LOGOS, ASSET_ICONS):
        candidate=folder / (slug + '.svg')
        if candidate.exists() and candidate.stat().st_size>40:
            return QIcon(str(candidate))
    return QIcon()

def package_icon(pid, name, source="winget"):
    """Never invent an official logo: use a verified known asset, otherwise a neutral monogram."""
    existing = icon_for(pid, source)
    if not existing.isNull():
        return existing
    pix = QPixmap(96, 96)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor('#39738a'))
    painter.drawRoundedRect(3, 3, 90, 90, 22, 22)
    painter.setPen(QPen(QColor('#ffffff')))
    font = painter.font()
    font.setBold(True)
    font.setPixelSize(46)
    painter.setFont(font)
    letter = (name or pid or '?').strip()[:1].upper()
    painter.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, letter)
    painter.end()
    return QIcon(pix)


def installed_program_icon(item):
    """Prefer the installed application's own registered icon on Windows.

    DisplayIcon can contain quoted executable paths with an icon-index suffix.
    Never execute or download from this field; only inspect an existing local file.
    """
    raw=str(item.get('display_icon') or '').strip()
    if raw and sys.platform=='win32':
        import re as _re
        match=_re.match(r'^"([^"]+)"(?:\s*,\s*-?\d+)?$',raw)
        if match: candidate=match.group(1)
        else: candidate=_re.sub(r',\s*-?\d+\s*$', '',raw).strip()
        candidate=os.path.expandvars(candidate)
        path=Path(candidate)
        if path.is_file() and path.suffix.casefold() in ('.exe','.ico','.dll'):
            if path.suffix.casefold()=='.ico':
                icon=QIcon(str(path))
            else:
                from PySide6.QtWidgets import QFileIconProvider
                from PySide6.QtCore import QFileInfo
                icon=QFileIconProvider().icon(QFileInfo(str(path)))
            if not icon.isNull():
                sizes=icon.availableSizes()
                if sizes and max(min(s.width(),s.height()) for s in sizes)<24:
                    return package_icon(str(item.get('id') or name),name,'installed')
                return icon
    return package_icon(str(item.get('id') or item.get('name') or ''),str(item.get('name') or ''),'installed')


def parse_driver_package_output(output):
    """Display exported driver packages. Accept Turkish and English PnPUtil labels."""
    import re
    aliases = {
        'published': ('published name', 'yayımlanan ad', 'yayımlanan adı', 'yayınlanan ad', 'yayınlanan adı', 'yayimlanan ad'),
        'original': ('original name', 'özgün ad', 'orijinal ad'),
        'provider': ('provider name', 'sağlayıcı adı', 'sağlayıcı'),
        'class': ('class name', 'sınıf adı', 'sınıf'),
        'version': ('driver version', 'sürücü sürümü', 'sürüm'),
        'date': ('driver date', 'sürücü tarihi', 'tarih'),
        'date_version': ('driver date and version', 'sürücü tarihi ve sürümü', 'sürücü tarihi ve sürüm', 'driver date and version'),
    }
    records=[]; entry={}
    for line in output.replace('\r','').split('\n'):
        if ':' not in line:
            if not line.strip() and entry.get('published'):
                records.append(entry);entry={}
            continue
        key,value=line.split(':',1)
        key=key.strip().casefold();value=value.strip()
        field=next((field for field,variants in aliases.items() if key in variants),None)
        if not field:continue
        if field=='published' and entry.get('published'):
            records.append(entry);entry={}
        if field=='date_version':
            entry['date_version']=value
            matches=list(re.finditer(r'(?<!\d)(\d+(?:\.\d+){2,})(?!\d)',value))
            found=matches[-1] if matches else None
            if found:entry['version']=found.group(1)
            entry['date']=value.replace(found.group(1),'').strip(' ,;') if found else value
        elif field=='version' and re.search(r'\d{1,4}[/.\-]\d{1,2}[/.\-]\d{1,4}',value):
            found=re.search(r'(?<!\d)(\d+(?:\.\d+){2,})(?!\d)',value)
            entry['version']=found.group(1) if found else value
            if found:entry['date']=value.replace(found.group(1),'').strip(' ,;')
        else:
            entry[field]=value
    if entry.get('published'):records.append(entry)
    return records

def upgrade_stage(line):
    """Conservative stage estimates, not a fabricated network-transfer percentage."""
    lower = line.lower()
    if 'successfully installed' in lower or 'başarıyla yüklendi' in lower:
        return 'Tamamlandı', 100
    if 'starting package install' in lower or 'installing' in lower or 'yükleniyor' in lower:
        return 'Yükleniyor', 80
    if 'successfully verified installer hash' in lower or 'verified installer' in lower:
        return 'Doğrulandı', 68
    if 'downloading ' in lower or 'indiriliyor' in lower:
        return 'İndiriliyor', 30
    if lower.startswith('found ') or 'paket bulundu' in lower:
        return 'Paket bulundu', 12
    if 'error' in lower or 'failed' in lower or 'başarısız' in lower:
        return 'Hata', None
    return None


class IconFetcher(QThread):
    progress=Signal(str)
    done=Signal(int, int)
    def run(self):
        LOGOS.mkdir(parents=True,exist_ok=True)
        success=0;failed=0
        for slug,color in ICON_META.values():
            dest=LOGOS/(slug+'.svg')
            if dest.exists(): success+=1;continue
            try:
                url='https://raw.githubusercontent.com/simple-icons/simple-icons/develop/icons/'+slug+'.svg'
                req=urllib.request.Request(url,headers={'User-Agent':'RunDows/0.2'})
                with urllib.request.urlopen(req,timeout=8) as resp: data=resp.read(100_000)
                if not data.startswith(b'<svg') or b'</svg>' not in data: raise ValueError('Not valid SVG')
                raw=data.decode('utf-8').replace('<svg ', f'<svg fill="{color}" ',1)
                tmp=dest.with_suffix('.tmp');tmp.write_text(raw,encoding='utf-8');tmp.replace(dest)
                success+=1;self.progress.emit(slug+' logo indirildi')
            except (OSError,ValueError,UnicodeError) as e:
                failed+=1;self.progress.emit(slug+': '+str(e)[:70])
        self.done.emit(success,failed)

class DynamicLogoWorker(QThread):
    """Strict name-to-brand mapping and network fetch outside the GUI thread."""
    completed = Signal(list)
    def __init__(self, packages):
        super().__init__()
        self.packages = packages
    def run(self):
        results=[]
        try:
            index=read_index(LOGOS)
            for source,pid,title in self.packages:
                try:
                    match=index_lookup(index,title,pid,ICON_META if source=='winget' else {})
                    if match:
                        path=fetch_icon(LOGOS,match[0],match[1])
                        results.append((source,pid,str(path)))
                except (OSError,ValueError,UnicodeError):
                    continue
        except (OSError,ValueError,UnicodeError):
            pass  # No internet: neutral icons remain; retry after restart.
        self.completed.emit(results)

# Winget exposes a text table rather than a stable JSON search interface.
# Parse only IDs in the bounded column and never guess from malformed rows.
PACKAGE_ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+\-]{1,180}\Z")

def parse_winget_search(output):
    def table_rows(text, count):
        lines=re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", text).replace("\r", "\n").splitlines()
        for i,line in enumerate(lines):
            if not re.fullmatch(r"[\s-]{5,}",line) or line.count("-")<5 or i==0:continue
            header=lines[i-1]
            segments=list(re.finditer(r"\S.*?(?=\s{2,}\S|\s*$)",header))
            starts=[x.start() for x in segments]
            if len(starts)<count:continue
            for row in lines[i+1:]:
                if not row.strip():continue
                if re.fullmatch(r"[\s-]{5,}",row) and row.count("-")>=5:break
                parts=[row[starts[j]:starts[j+1]].strip() for j in range(len(starts)-1)]
                parts.append(row[starts[-1]:].strip())
                yield parts
            return
    rows=[];seen=set()
    for cols in table_rows(output,3):
        if len(cols)<3:continue
        name,pid=cols[:2]
        valid=re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+\-]{1,180}",pid)
        if not name or not valid or pid.lower() in seen:continue
        seen.add(pid.lower());rows.append((name,'winget',pid,'Arama sonucu'))
    return rows[:200]

def search_github_repositories(term, timeout=12, opener=None):
    """Fetch public repository discovery metadata, never executable download URLs."""
    if not 2 <= len(term.strip()) <= 120:
        return []
    url = 'https://api.github.com/search/repositories?' + urllib.parse.urlencode({
        'q': term.strip() + ' in:name', 'per_page': 12, 'sort': 'best-match',
    })
    req = urllib.request.Request(url, headers={
        'Accept': 'application/vnd.github+json',
        'User-Agent': 'RunDows/0.9.8 (public software discovery)',
    })
    opener = opener or urllib.request.urlopen
    with opener(req, timeout=timeout) as response:
        payload = json.loads(response.read(300_000).decode('utf-8'))
    result = []
    for item in payload.get('items', []):
        name, target = item.get('full_name', ''), item.get('html_url', '')
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', name):
            continue
        if target != 'https://github.com/' + name:
            continue
        result.append({'name': name, 'url': target, 'description': str(item.get('description') or '')[:140], 'source': 'GitHub'})
    return result



def parse_choco_search(output):
    """Chocolatey --limit-output emits package|version. Discovery only."""
    found = []
    for line in output.splitlines():
        cells = line.strip().split('|')
        if len(cells) != 2: continue
        package, version = cells
        if PACKAGE_ID_RE.fullmatch(package) and version and len(version)<80:
            found.append({'name':package,'id':package,'version':version,'source':'Chocolatey',
                          'url':'https://community.chocolatey.org/packages/'+urllib.parse.quote(package,safe='')})
    return found[:60]


def parse_scoop_search(output):
    """Scoop search is presentation-oriented; extract only strongly bounded entries."""
    results=[]
    for line in output.splitlines():
        stripped=re.sub(r'\x1b\[[0-?]*[ -/]*[@-~]','',line).strip()
        match=re.match(r'^([A-Za-z0-9][A-Za-z0-9._-]{1,100})\s+\(([^()]{1,60})\)\s*$',stripped)
        if match:
            name,bucket=match.groups()
            results.append({'name':name,'id':name,'version':'—','source':'Scoop',
                            'url':discovery_url('Scoop paketleri',name)})
    return results[:60]


def extra_package_search(term, runner=None, which=None):
    """Optional local CLIs only; no unsupported HTML scraping or silent installs."""
    runner=runner or subprocess.run
    which=which or shutil.which
    rows=[];notes=[]
    for executable,cmd,parser in (
        ('choco',['choco','search',term,'--limit-output'],parse_choco_search),
        ('scoop',['scoop','search',term],parse_scoop_search),
    ):
        if not which(executable):
            notes.append(executable+' kurulu değil')
            continue
        try:
            result=runner(cmd,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=35,
                          creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if result.returncode==0: rows.extend(parser(result.stdout))
            else: notes.append(executable+' araması başarısız')
        except (OSError,subprocess.TimeoutExpired) as exc:
            notes.append(executable+': '+str(exc)[:80])
    return rows,'; '.join(notes)

def normalize_software_name(name):
    """Conservative matching for comparison only, never for installation."""
    name = re.sub(r'[^a-z0-9]+', ' ', name.casefold()).strip()
    return re.sub(r'\s+', ' ', name)


def source_classification(source):
    """Source metadata is not a security guarantee."""
    if source == 'winget': return 'Paket yöneticisi · kurulum onaylı'
    if source == 'Microsoft Store': return 'Microsoft Store · mağaza kaynağı'
    if source in ('Chocolatey', 'Scoop'): return 'Topluluk paket yöneticisi · dış bağlantı'
    if source == 'GitHub': return 'GitHub projesi · yayıncı doğrulanmadı'
    return 'Dış kaynak · doğrulanmadı'


def comparison_groups(items):
    """Case-insensitive exact display-name grouping, never merge installer IDs."""
    grouped = {}
    for item in items:
        name = normalize_software_name(item.get('name', ''))
        if not name: continue
        grouped.setdefault(name, []).append(item)
    return grouped

class WingetSearchWorker(QThread):
    completed=Signal(str,list,str,list,str,list,str)
    def __init__(self,term):
        super().__init__();self.term=term
    def run(self):
        winget_items=[]; winget_error=''; github_items=[]; github_error=''; extra_items=[]; extra_error=''
        if sys.platform == 'win32':
            try:
                result=subprocess.run(['winget','search','--query',self.term,'--source','winget','--accept-source-agreements','--disable-interactivity'],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=60,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                winget_items=parse_winget_search(result.stdout)
                if not winget_items:
                    winget_error = result.stderr.strip() or result.stdout.strip()[:250] or 'Sonuç bulunamadı'
            except (OSError,subprocess.TimeoutExpired) as exc:
                winget_error = str(exc)
            # Microsoft Store is queried only on Windows; it is a distinct winget source.
            try:
                store=subprocess.run(['winget','search','--query',self.term,'--source','msstore',
                                      '--accept-source-agreements','--disable-interactivity'],
                                     capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=35,
                                     creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                if store.returncode == 0:
                    for name,_,pid,_ in parse_winget_search(store.stdout):
                        extra_items.append({'name':name,'id':pid,'source':'Microsoft Store','version':'—',
                                            'url':discovery_url('Microsoft Store',name)})
                else:
                    extra_error = 'Microsoft Store araması başarısız'
            except (OSError,subprocess.TimeoutExpired):
                extra_error = 'Microsoft Store kaynağına erişilemedi'
            local_rows,local_error=extra_package_search(self.term)
            extra_items.extend(local_rows)
            extra_error='; '.join(x for x in (extra_error,local_error) if x)
        else:
            winget_error = 'Winget yalnızca Windows üzerinde taranır.'
        try:
            github_items=search_github_repositories(self.term)
        except (OSError, ValueError, UnicodeError, json.JSONDecodeError) as exc:
            github_error=str(exc)
        self.completed.emit(self.term,winget_items,winget_error,github_items,github_error,extra_items,extra_error)

class InstallWorker(QThread):
    output=Signal(str)
    progress=Signal(int,int,str)
    completed=Signal(int,int)
    failed_packages=Signal(list)
    package_result=Signal(int,str,bool)
    def __init__(self, ids):
        super().__init__();self.ids=list(ids);self.abort=False;self.process=None
    def cancel(self):
        self.abort=True
        if self.process and self.process.poll() is None:
            self.process.terminate()
    def run(self):
        ok=0;failed=0;failed_ids=[]
        for number,pid in enumerate(self.ids,1):
            if self.abort:break
            self.progress.emit(number,len(self.ids),pid)
            cmd=['winget','install','--id',pid,'--exact','--source','winget','--accept-source-agreements','--accept-package-agreements','--disable-interactivity']
            self.output.emit('> '+' '.join(cmd)+'\n')
            ret=None
            try:
                flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
                self.process=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,text=True,errors='replace',creationflags=flags)
                for line in self.process.stdout:
                    self.output.emit(line.rstrip())
                    if self.abort:break
                ret=self.process.wait()
                if ret==0 and not self.abort:ok+=1
                else:
                    failed+=1;failed_ids.append(pid)
                    self.output.emit('İşlem başarısız: '+pid+' (kod '+str(ret)+')')
            except OSError as exc:
                failed+=1;failed_ids.append(pid);self.output.emit('Başlatılamadı: '+str(exc))
            finally:self.process=None
            self.package_result.emit(number,pid,ret==0 and not self.abort)
        self.failed_packages.emit(failed_ids)
        self.completed.emit(ok,failed)



def parse_winget_upgrades(output):
    def table_rows(text, count):
        lines=re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", text).replace("\r", "\n").splitlines()
        for i,line in enumerate(lines):
            if not re.fullmatch(r"[\s-]{5,}",line) or line.count("-")<5 or i==0:continue
            header=lines[i-1]
            segments=list(re.finditer(r"\S.*?(?=\s{2,}\S|\s*$)",header))
            starts=[x.start() for x in segments]
            if len(starts)<count:continue
            for row in lines[i+1:]:
                if not row.strip():continue
                if re.fullmatch(r"[\s-]{5,}",row) and row.count("-")>=5:break
                parts=[row[starts[j]:starts[j+1]].strip() for j in range(len(starts)-1)]
                parts.append(row[starts[-1]:].strip())
                yield parts
            return
    parsed=[];seen=set()
    for cols in table_rows(output,4):
        if len(cols)<4:continue
        name,pid,current,new=cols[:4]
        source=cols[4] if len(cols)>4 else 'winget'
        if not (name and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+\-]{1,180}",pid) and current and new):continue
        if current==new or pid.lower() in seen:continue
        if any(x in new.lower() for x in ('unknown','bilinmiyor','<','>')):continue
        seen.add(pid.lower())
        parsed.append({'name':name,'id':pid,'current':current,'available':new,'source':source})
    return parsed

class SelfUpdateWorker(QThread):
    finished_check = Signal(object, str)
    def __init__(self, current=None, update=None, parent=None):
        super().__init__(parent)
        self.current = current
        self.update = update
    def run(self):
        try:
            from rundows.updater.self_update import find_update, download_verified
            if self.update is None:
                self.finished_check.emit(find_update(self.current), "")
            else:
                installer = download_verified(self.update)
                self.finished_check.emit({"update": self.update, "installer": str(installer)}, "")
        except Exception as exc:
            self.finished_check.emit(None, str(exc))


class UpgradeScanWorker(QThread):
    completed=Signal(list,str)
    def run(self):
        try:
            result=subprocess.run(['winget','upgrade','--source','winget','--accept-source-agreements','--disable-interactivity'],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=75,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            entries=parse_winget_upgrades(result.stdout)
            # Exit codes vary on no-updates; don't label unparseable output as success.
            raw=result.stdout.lower()
            no_updates=any(x in raw for x in ('no installed package','no applicable update','no available upgrade','güncelleştirme yok','güncelleme yok','güncelleştirme bulunamadı'))
            has_table=bool(re.search(r'^\s*-{5,}\s*$',result.stdout,re.M))
            if not entries and not no_updates and (result.returncode or has_table):
                self.completed.emit([], 'Winget tablosu okunamadı veya komut başarısız. Çıktı: '+(result.stderr.strip() or result.stdout.strip() or str(result.returncode))[:500])
            else:self.completed.emit(entries,'')
        except (OSError,subprocess.TimeoutExpired) as e:self.completed.emit([],str(e))


class UpgradeWorker(QThread):
    progress=Signal(int,int,str)
    output=Signal(str)
    completed=Signal(int,int,bool)
    failures=Signal(list)
    def __init__(self,ids):
        super().__init__();self.ids=list(ids);self.abort=False;self.process=None
    def cancel(self):
        self.abort=True
        if self.process and self.process.poll() is None:self.process.terminate()
    def run(self):
        ok=failed=0
        failed_ids=[]
        for n,pid in enumerate(self.ids,1):
            if self.abort:break
            self.progress.emit(n,len(self.ids),pid)
            cmd=['winget','upgrade','--id',pid,'--exact','--source','winget','--accept-source-agreements','--accept-package-agreements','--disable-interactivity']
            self.output.emit('> '+' '.join(cmd))
            try:
                self.process=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,text=True,errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                for line in self.process.stdout:
                    self.output.emit(line.rstrip())
                    if self.abort:break
                ret=self.process.wait()
                if ret==0 and not self.abort:ok+=1
                else:
                    failed+=1
                    failed_ids.append(pid)
                    self.output.emit(f'Başarısız: {pid} (kod {ret})')
            except OSError as exc:
                failed+=1
                failed_ids.append(pid)
                self.output.emit(f'Başarısız: {pid} ({exc})')
            finally:self.process=None
        self.failures.emit(failed_ids)
        self.completed.emit(ok,failed,self.abort)

class FullInventoryWorker(QThread):
    completed = Signal(list, str)
    def run(self):
        try: self.completed.emit(installed_program_inventory(), '')
        except Exception as exc: self.completed.emit([], str(exc))


class InventoryWorker(QThread):
    completed = Signal(list, str)
    def run(self):
        try:
            self.completed.emit(list_installed_packages(), '')
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            self.completed.emit([], str(exc))


class TaskWorker(QThread):
    """Run blocking backup and PnPUtil operations off the GUI thread."""
    succeeded = Signal(object)
    failed = Signal(str)
    def __init__(self, operation, *args):
        super().__init__()
        self.operation = operation
        self.args = args
    def run(self):
        try:
            self.succeeded.emit(self.operation(*self.args))
        except Exception as exc:
            self.failed.emit(str(exc))

class DriverBulkInstallWorker(QThread):
    """Emit coarse steps without pretending to have actual byte progress."""
    step=Signal(int,int,str)
    succeeded=Signal(object)
    failed=Signal(str)
    def __init__(self,selections,backup):
        super().__init__()
        self.selections=list(selections)
        self.backup=backup
    def run(self):
        try:
            result=install_confirmed_wua_batch(
                self.selections,self.backup,
                lambda i,n,stage:self.step.emit(i,n,stage))
            self.succeeded.emit(result)
        except Exception as exc:
            self.failed.emit(str(exc))

DARK = """
QScrollBar:vertical {background:#13283B;width:10px;margin:2px 1px;border:none;border-radius:5px}
QScrollBar::handle:vertical {background:#537A95;min-height:28px;border-radius:4px}
QScrollBar::handle:vertical:hover {background:#48B3D9}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0px;border:none;background:transparent}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {background:transparent}
QScrollBar:horizontal {background:#13283B;height:10px;margin:1px 2px;border:none;border-radius:5px}
QScrollBar::handle:horizontal {background:#537A95;min-width:28px;border-radius:4px}
QScrollBar::handle:horizontal:hover {background:#48B3D9}
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {width:0px;border:none;background:transparent}
QScrollBar::add-page:horizontal,QScrollBar::sub-page:horizontal {background:transparent}

QWidget {background:#13283B;color:#e7f2fc;font-family:'Segoe UI';font-size:12px}
QLabel {background:transparent;border:none}
QFrame#sidebar QLabel {background:transparent}
QFrame#panel QLabel,QFrame#hero QLabel {background:transparent}
QFrame#sidebar {background:#102338;border-right:1px solid #2A5169}
QFrame#panel {background:#1B3951;border:1px solid #39647C;border-radius:13px}
QFrame#hero {background:#234661;border:1px solid #407F9A;border-radius:15px}
QFrame#panel:hover {border-color:#38a6cf}
QPushButton {background:#254C67;color:#d9f5ff;border:1px solid #256084;border-radius:9px;padding:10px 13px;text-align:left}
QPushButton:hover {background:#306887;border-color:#15bdf1}
QPushButton:pressed {background:#178DB4}
QPushButton:disabled {background:#29465B;color:#7195aa;border-color:#21435c}
QPushButton:focus {border:2px solid #44dafa}
QPushButton#inventoryTab[active="true"] {background:#225A78;color:#5be6ff;border:1px solid #15d3fb;font-weight:700}
QPushButton#quick {background:#244C67;border:1px solid #376D8A;border-radius:12px;padding:16px;text-align:left;font-size:13px;font-weight:650;min-height:70px}
QPushButton#quick:hover {background:#306785;border-color:#32d4ff}
QPushButton#primary {background:#02aee6;color:#031629;border:none;font-weight:700;text-align:center}
QPushButton#primary:hover {background:#42d8ff}
QPushButton#nav {background:transparent;border:none;border-radius:11px;padding:9px 13px;text-align:left;font-size:13px;font-weight:600}
QPushButton#nav:hover {background:#2A4F67;border:1px solid #225d7e}
QPushButton#nav[active="true"] {background:#225A78;color:#5be6ff;border-left:3px solid #15d3fb;font-weight:700}
QComboBox QAbstractItemView {background:#1B3951;color:#e7f2fc;border:1px solid #39647C;border-radius:11px;padding:7px;outline:0px;selection-background-color:#306887;selection-color:#ffffff}
QComboBox::drop-down {border:0px;width:27px}
QMessageBox {background:#1B3951}
QLineEdit,QComboBox {background:#25475F;color:#f2fbff;border:1px solid #41718A;border-radius:8px;padding:10px}
QTableWidget {background:#19364D;alternate-background-color:#24465E;border:1px solid #375D74;border-radius:10px;gridline-color:#3A6178}
QHeaderView::section {background:#2A4C64;color:#a4d9f1;border:none;padding:10px}
QScrollArea {border:none}
QLabel#muted {color:#8bb4cb}
QProgressBar {background:#294C63;border:0;border-radius:6px;height:11px}
QProgressBar::chunk {background:#04b8dd;border-radius:6px}
"""
LIGHT = """
QScrollBar:vertical {background:#EDF5F9;width:10px;margin:2px 1px;border:none;border-radius:5px}
QScrollBar::handle:vertical {background:#A5C1D1;min-height:28px;border-radius:4px}
QScrollBar::handle:vertical:hover {background:#2499C6}
QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {height:0px;border:none;background:transparent}
QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical {background:transparent}
QScrollBar:horizontal {background:#EDF5F9;height:10px;margin:1px 2px;border:none;border-radius:5px}
QScrollBar::handle:horizontal {background:#A5C1D1;min-width:28px;border-radius:4px}
QScrollBar::handle:horizontal:hover {background:#2499C6}
QScrollBar::add-line:horizontal,QScrollBar::sub-line:horizontal {width:0px;border:none;background:transparent}
QScrollBar::add-page:horizontal,QScrollBar::sub-page:horizontal {background:transparent}

QWidget {background:#edf5f9;color:#16334d;font-family:'Segoe UI';font-size:12px}
QLabel {background:transparent;border:none}
QFrame#sidebar QLabel {background:transparent}
QFrame#panel QLabel,QFrame#hero QLabel {background:transparent}
QFrame#sidebar {background:#ffffff;border-right:1px solid #c7d9e4}
QFrame#panel {background:#ffffff;border:1px solid #d1e0ea;border-radius:13px}
QFrame#hero {background:#e6f7ff;border:1px solid #b5dfee;border-radius:15px}
QFrame#panel:hover {border-color:#49aed0}
QPushButton {background:#f4fafc;color:#153d55;border:1px solid #c6dce9;border-radius:9px;padding:10px 13px;text-align:left}
QPushButton:hover {background:#daf2fc;border-color:#39bde5}
QPushButton:pressed {background:#a0d9ec}
QPushButton:disabled {background:#edf0f3;color:#8c9fac;border-color:#d9e2e6}
QPushButton:focus {border:2px solid #0798bf}
QPushButton#inventoryTab[active="true"] {background:#dbf4fc;color:#027fb3;border:1px solid #08add9;font-weight:700}
QPushButton#quick {background:#f2faff;border:1px solid #c5dceb;border-radius:12px;padding:16px;text-align:left;font-size:13px;font-weight:650;min-height:70px}
QPushButton#quick:hover {background:#dff3ff;border-color:#36aad3}
QPushButton#primary {background:#069cd4;color:white;border:none;font-weight:700;text-align:center}
QPushButton#nav {background:transparent;border:0;border-radius:11px;padding:9px 13px;text-align:left;font-size:13px;font-weight:600}
QPushButton#nav:hover {background:#e8f6ff;border:1px solid #b2e4f6}
QPushButton#nav[active="true"] {background:#dbf4fc;color:#027fb3;border-left:3px solid #08add9;font-weight:700}
QComboBox QAbstractItemView {background:#ffffff;color:#16334d;border:1px solid #c5dae6;border-radius:11px;padding:7px;outline:0px;selection-background-color:#daf2fc;selection-color:#16334d}
QComboBox::drop-down {border:0px;width:27px}
QMessageBox {background:#ffffff}
QLineEdit,QComboBox {background:white;color:#183b52;border:1px solid #c5dae6;border-radius:8px;padding:10px}
QTableWidget {background:white;alternate-background-color:#f3f8fc;border:1px solid #c5dae6;border-radius:10px;gridline-color:#dbe7ee}
QHeaderView::section {background:#e8f3f9;color:#23516e;border:none;padding:10px}
QScrollArea {border:none}
QLabel#muted {color:#52768d}
QProgressBar {background:#dbeaf2;border:0;border-radius:6px;height:11px}
QProgressBar::chunk {background:#029fcb;border-radius:6px}
"""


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

def card_icon(name):
    symbol, color = CARD_ICONS.get(name, ('house', '#45cfff'))
    source = BASE / 'assets' / 'nav' / (symbol + '-idle.svg')
    if not source.is_file(): return QIcon()
    # Generate colored vector assets once; keep SVG lines crisp on HiDPI displays.
    import xml.etree.ElementTree as ET
    try:
        root = ET.fromstring(source.read_text(encoding='utf-8'))
        for elem in root.iter():
            for key in ('stroke','fill'):
                old = elem.attrib.get(key,'')
                if old and old.lower() not in ('none','transparent') and not old.startswith('url('):
                    elem.set(key,color)
        data = ET.tostring(root, encoding='utf-8')
        from PySide6.QtSvg import QSvgRenderer
        from PySide6.QtGui import QPainter
        pix = QPixmap(64,64);pix.fill(Qt.GlobalColor.transparent)
        painter=QPainter(pix); QSvgRenderer(data).render(painter);painter.end()
        return QIcon(pix)
    except (OSError, ValueError, ET.ParseError): return QIcon(str(source))

def label(text, size=12, bold=False, muted=False):
    w=QLabel(str(text)); w.setWordWrap(True)
    f=w.font(); f.setPointSize(size); f.setBold(bold); w.setFont(f)
    if muted: w.setObjectName('muted')
    return w

def button(text, callback, primary=False):
    w=QPushButton(text); w.clicked.connect(callback)
    if primary: w.setObjectName('primary')
    return w

def panel(layout=None, hero=False):
    f=QFrame(); f.setObjectName('hero' if hero else 'panel')
    if layout is not None: f.setLayout(layout)
    return f

def vbox(space=10):
    l=QVBoxLayout();l.setContentsMargins(17,17,17,17);l.setSpacing(space);return l

def hbox(space=10):
    l=QHBoxLayout();l.setContentsMargins(0,0,0,0);l.setSpacing(space);return l

class QComboBox(QtComboBox):
    """Consistent dropdown padding and row height for every in-app selector."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        view = QListView(self)
        view.setUniformItemSizes(True)
        view.setSpacing(2)
        view.setMinimumWidth(260)
        self.setView(view)
        self.setMinimumHeight(38)


class QMessageBox(QtMessageBox):
    """Centralized Turkish, styled confirmation/information dialogs."""
    _LABELS = {
        QtMessageBox.StandardButton.Yes: 'Evet',
        QtMessageBox.StandardButton.No: 'Hayır',
        QtMessageBox.StandardButton.Ok: 'Tamam',
        QtMessageBox.StandardButton.Cancel: 'İptal',
        QtMessageBox.StandardButton.Close: 'Kapat',
        QtMessageBox.StandardButton.Retry: 'Yeniden dene',
        QtMessageBox.StandardButton.Abort: 'Durdur',
        QtMessageBox.StandardButton.Ignore: 'Yoksay',
        QtMessageBox.StandardButton.Save: 'Kaydet',
        QtMessageBox.StandardButton.Discard: 'Vazgeç',
    }

    @classmethod
    def _show(cls, icon, parent, title, message, buttons=None, default=None):
        dialog = cls(parent)
        dialog.setIcon(icon)
        dialog.setWindowTitle(title)
        dialog.setText(str(message))
        dialog.setTextFormat(Qt.TextFormat.PlainText)
        dialog.setStandardButtons(buttons if buttons is not None else cls.StandardButton.Ok)
        if default is not None:
            dialog.setDefaultButton(default)
        dialog.setMinimumWidth(395)
        # The application stylesheet provides the palette and rounded buttons.
        for flag, translated in cls._LABELS.items():
            target = dialog.button(flag)
            if target:
                target.setText(translated)
                target.setMinimumWidth(86)
        return cls.StandardButton(dialog.exec())

    @classmethod
    def information(cls, parent, title, message, buttons=None, default=None):
        return cls._show(cls.Icon.Information, parent, title, message, buttons, default)

    @classmethod
    def warning(cls, parent, title, message, buttons=None, default=None):
        return cls._show(cls.Icon.Warning, parent, title, message, buttons, default)

    @classmethod
    def question(cls, parent, title, message, buttons=None, default=None):
        if buttons is None:
            buttons = cls.StandardButton.Yes | cls.StandardButton.No
        if default is None:
            default = cls.StandardButton.No
        return cls._show(cls.Icon.Question, parent, title, message, buttons, default)


class Main(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('RunDows — Kur. Güncelle. Hazırla.')
        if ICON.exists(): self.setWindowIcon(QIcon(str(ICON)))
        self.resize(1420,870); self.setMinimumSize(1030,660)
        self.prefs=QSettings('RunDows','RunDows');self.language=self.prefs.value('language','tr');self.language=self.language if self.language in ('tr','en') else 'tr';self.theme=self.prefs.value('theme','dark');self.theme=self.theme if self.theme in ('dark','light') else 'dark';self.operation_center=OperationCenter();self.operation_queue=OperationQueue();self.nav=[];self.pages=[];self.selected=set();self.extra_packages=set();self.current=0;self.icon_worker=None;self.installer_worker=None;self.scan_worker=None;self.upgrade_worker=None;self.available_upgrades=[];self.upgrades_scanned_once=False;self.selected_upgrades=set();self.installed_catalog_ids=set();self.catalog_scan_worker=None;self.catalog_scan_busy=False;self.installed_inventory=[];self.installed_source_filter='all';self.installer_mode='Gerekli Programlar';self.remote_items=[];self.github_items=[];self.extra_source_items=[];self.remote_search_worker=None;self.remote_query="";self.source_filter=None;self.dynamic_logo_worker=None;self.logo_pending={};self.logo_attempted=set()
        try:
            cache=LOGOS/'resolved-logo-map.json'
            if cache.is_file():
                saved=json.loads(cache.read_text(encoding='utf-8'))
                RESOLVED_LOGOS.update({tuple(key.split('\0',1)):path for key,path in saved.items()
                                       if '\0' in key and Path(path).is_file()})
        except (OSError,ValueError,TypeError):
            pass
        self._ui();self.apply_theme();self.switch(0);self.apply_language()
        from PySide6.QtCore import QTimer
        QTimer.singleShot(1000, self.auto_fetch_icons)
        QTimer.singleShot(1500, lambda: self.queue_logos([("winget",pid,name) for name,_,pid,_ in CATALOG]))

    def queue_operation_worker(self,operation_id,worker):
        def start():
            self.operation_center.update(operation_id,state='running',stage='Başlatılıyor')
            self.refresh_operations()
            try:
                worker.start()
            except Exception as exc:
                self.operation_center.log(operation_id, f"Worker start failed: {type(exc).__name__}: {exc}")
                self.operation_center.update(operation_id,state='failed',stage='İşlem başlatılamadı')
                self.refresh_operations()
                self.operation_queue.finish(operation_id)
        worker.finished.connect(lambda:self.operation_queue.finish(operation_id))
        queued=not self.operation_queue.submit(operation_id,start)
        if queued:
            self.operation_center.update(operation_id,state='queued',stage='Sırada')
            self.refresh_operations()
        return queued

    def operation_begin(self,kind,name):
        operation_id=self.operation_center.add(kind,name)
        self.refresh_operations()
        return operation_id

    def operation_finish(self,operation_id,success,failed=0,cancelled=False):
        state='cancelled' if cancelled else ('failed' if failed else 'success')
        progress=100 if state=='success' else None
        self.operation_center.update(operation_id,state=state,stage=operation_result(success,failed,cancelled,self.language),percent=progress)
        self.refresh_operations()

    def toggle_operation_details(self, checked):
        self.operation_expanded_area.setVisible(checked)
        self.operation_expand_toggle.setText('Ayrıntıları gizle  ▴' if checked else 'Ayrıntıları aç  ▾')

    def remember_operation_selection(self):
        row=self.operation_table.currentRow()
        cell=self.operation_table.item(row,0) if row>=0 else None
        if cell is not None:
            self._operation_selected_id=cell.data(Qt.ItemDataRole.UserRole)
        self.refresh_operation_details()

    def refresh_operations(self):
        if not hasattr(self,'operation_table'):return
        table=self.operation_table
        counts={state:sum(item.state==state for item in self.operation_center.items)
                for state in ('queued','running','cancelling','success','failed','cancelled','launched')}
        if hasattr(self,'operation_summary'):
            running=counts['running']+counts['cancelling']
            if self.language=='en':
                summary=f"Running: {running}  ·  Queued: {counts['queued']}  ·  Completed: {counts['success']}  ·  Failed: {counts['failed']}  ·  Cancelled: {counts['cancelled']}  ·  Launched: {counts['launched']}"
            else:
                summary=f"Devam eden: {running}  ·  Sırada: {counts['queued']}  ·  Başarılı: {counts['success']}  ·  Başarısız: {counts['failed']}  ·  İptal: {counts['cancelled']}  ·  Başlatıldı: {counts['launched']}"
            if not self.operation_center.items:
                summary='Henüz işlem yapılmadı.' if self.language!='en' else 'No operations yet.'
            else:
                active=next((item for item in reversed(self.operation_center.items)
                             if item.state in ('running','cancelling')),None)
                if active is not None:
                    progress=f" · {active.percent}%" if active.percent is not None else ''
                    summary=f"{active.name} · {active.stage}{progress}  |  {summary}"
            self.operation_summary.setText(summary)
            self.operation_summary.setToolTip(summary)
        old_id=getattr(self,'_operation_selected_id',None)
        selected=table.currentRow()
        if old_id is None and selected>=0 and table.item(selected,0):
            old_id=table.item(selected,0).data(Qt.ItemDataRole.UserRole)
        ordered=sorted(self.operation_center.items,key=lambda item:(item.state not in ('running','cancelling'),item.state!='queued',-item.id))
        filter_index=self.operation_status_filter.currentIndex() if hasattr(self,'operation_status_filter') else 0
        groups={
            1: {'running','cancelling'},
            2: {'queued'},
            3: {'success','launched'},
            4: {'failed'},
            5: {'cancelled'},
        }
        if filter_index in groups:
            ordered=[item for item in ordered if item.state in groups[filter_index]]
        if hasattr(self,'operation_empty_label'):
            self.operation_empty_label.setVisible(not ordered)
            table.setVisible(bool(ordered))
        prior_signals=table.blockSignals(True)
        table.setRowCount(len(ordered))
        for row,item in enumerate(ordered):
            progress_text = '—' if item.state == 'queued' else str(item.percent) + '%'
            for col,value in enumerate((item.name,item.stage,progress_text,state_label(item.state,self.language))):
                cell=QTableWidgetItem(str(value))
                if col==0:
                    cell.setData(Qt.ItemDataRole.UserRole,item.id)
                    cell.setToolTip(item.name)
                elif col==1:
                    cell.setToolTip(item.stage)
                elif col==3:
                    cell.setToolTip(state_label(item.state,self.language))
                    if item.state in ('failed','cancelled','cancelling'):
                        font=cell.font()
                        font.setBold(True)
                        cell.setFont(font)
                table.setItem(row,col,cell)
            if old_id==item.id:table.setCurrentCell(row,0)
        table.blockSignals(prior_signals)
        self.refresh_operation_details()

    def refresh_operation_details(self):
        if not hasattr(self,'operation_detail_text'):return
        row=self.operation_table.currentRow()
        cell=self.operation_table.item(row,0) if row>=0 else None
        operation_id=cell.data(Qt.ItemDataRole.UserRole) if cell else None
        details=self.operation_center.details(operation_id,self.language) if operation_id is not None else ''
        item=self.operation_center.get(operation_id) if operation_id is not None else None
        if item and item.state=='failed' and item.kind in ('install','upgrade'):
            hint=installer_error_hint(item.exit_code,self.language)
            if hint:
                details+='\n\n'+('Öneri: ' if self.language=='tr' else 'Suggestion: ')+hint
        self.operation_detail_text.setPlainText(details)

    def copy_operation_details(self):
        QApplication.clipboard().setText(self.operation_detail_text.toPlainText())

    def export_operation_details(self):
        contents=self.operation_detail_text.toPlainText()
        if not contents:return
        target,_=QFileDialog.getSaveFileName(self,'Teknik kaydı dışa aktar','RunDows-islem-kaydi.txt','Metin (*.txt)')
        if target:
            try:
                Path(target).write_text(contents,encoding='utf-8')
            except OSError as exc:
                QMessageBox.warning(self,'Kayıt dışa aktarılamadı',safe_failure_detail(exc))

    def queue_logos(self, entries):
        """Merge search/update results and fetch asynchronously in bounded batches."""
        for source,pid,title in entries:
            key=(source,pid)
            if key not in self.logo_attempted and key not in RESOLVED_LOGOS and pid:
                self.logo_pending[key]=title
        if self.logo_pending and not (self.dynamic_logo_worker and self.dynamic_logo_worker.isRunning()):
            from PySide6.QtCore import QTimer
            QTimer.singleShot(50,self.start_dynamic_logos)

    def start_dynamic_logos(self):
        if self.dynamic_logo_worker and self.dynamic_logo_worker.isRunning(): return
        batch=[]
        for key,title in list(self.logo_pending.items())[:75]:
            self.logo_pending.pop(key,None)
            self.logo_attempted.add(key)
            batch.append((key[0],key[1],title))
        if not batch:return
        self.dynamic_logo_worker=self.retain_worker(DynamicLogoWorker(batch))
        self.dynamic_logo_worker.completed.connect(self.dynamic_logos_finished)
        self.dynamic_logo_worker.start()

    def dynamic_logos_finished(self,results):
        for source,pid,path in results: RESOLVED_LOGOS[(source,pid)]=path
        try:
            import json as _json
            cache=LOGOS/'resolved-logo-map.json'
            saved={f'{source}\0{pid}': str(path) for (source,pid),path in RESOLVED_LOGOS.items() if path}
            cache.parent.mkdir(parents=True,exist_ok=True)
            cache.write_text(_json.dumps(saved,ensure_ascii=False),encoding='utf-8')
        except OSError:
            pass
        self.refresh_catalog()
        self.render_upgrades()
        if self.logo_pending:
            from PySide6.QtCore import QTimer
            QTimer.singleShot(50,self.start_dynamic_logos)

    def auto_fetch_icons(self):
        """Fetch only known icon mappings asynchronously; no manual step required."""
        if not self.icon_worker or not self.icon_worker.isRunning():
            self.icon_worker =self.retain_worker(IconFetcher())
            self.icon_worker.done.connect(self.auto_icons_finished)
            self.icon_worker.start()

    def auto_icons_finished(self, ok, failed):
        self.refresh_catalog()
        if hasattr(self, 'upgrades_table'):
            self.render_upgrades()

    def _ui(self):
        root=QWidget();self.setCentralWidget(root);outer=QHBoxLayout(root)
        outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
        sidebar=QFrame(); sidebar.setObjectName('sidebar');sidebar.setFixedWidth(258)
        sl=QVBoxLayout(sidebar);sl.setContentsMargins(12,17,12,14);sl.setSpacing(7)
        brand=hbox(11);logo=QLabel();logo.setPixmap(QIcon(str(ICON)).pixmap(43,43));logo.setFixedSize(46,46);brand.addWidget(logo)
        txt=QVBoxLayout();txt.setContentsMargins(0,0,0,0);txt.setSpacing(2);txt.addWidget(label('RunDows',17,True));self.brand_subtitle=label('Windows yönetim merkezi',9,muted=True);txt.addWidget(self.brand_subtitle);brand.addLayout(txt,1);sl.addLayout(brand)
        sl.addSpacing(24)
        for i,(symbol,name) in enumerate(MENU):
            b=button('   '+name,lambda _=False,n=i:self.switch(n));b.setObjectName('nav');b.setMinimumHeight(45);b.setIcon(QIcon(str(BASE / 'assets' / 'nav' / (symbol+'-idle.svg'))));b.setIconSize(QSize(26,26));b.setToolTip(name);sl.addWidget(b);self.nav.append(b)
        sl.addStretch(1)
        sl.addWidget(label('RunDows  •  v'+APP_VERSION,10,muted=True));sl.addWidget(label('mburakharput',9,muted=True));outer.addWidget(sidebar)
        frame=QWidget();right=QVBoxLayout(frame);right.setContentsMargins(22,10,22,17);right.setSpacing(8)
        header=QHBoxLayout();header.setContentsMargins(0,0,0,0);header.addStretch()
        header.addWidget(button('◐  Tema değiştir',self.toggle_theme));right.addLayout(header)
        self.stack=QStackedWidget();right.addWidget(self.stack,1);outer.addWidget(frame,1)
        for i,(_,name) in enumerate(MENU):
            scroll=QScrollArea();scroll.setWidgetResizable(True)
            page=QWidget();body=QVBoxLayout(page);body.setContentsMargins(3,5,5,15);body.setSpacing(15)
            self.build_page(i,body);body.addStretch(1);scroll.setWidget(page);self.stack.addWidget(scroll)

    def switch(self,index):
        self.current=index;self.stack.setCurrentIndex(index)
        self.apply_language()
        self._refresh_nav_icons()
        if index == 0: self.refresh_dashboard()
        if index == 8: self.refresh_history()
        if index == 7: self.refresh_wizard_activity()
        for i,b in enumerate(self.nav):
            b.setProperty('active',str(i==index).lower());b.style().unpolish(b);b.style().polish(b)

    def apply_theme(self):
        self.setStyleSheet(DARK if self.theme=='dark' else LIGHT)
        self._refresh_nav_icons()
        self.refresh_theme_controls()
        for i,b in enumerate(self.nav):b.setProperty('active',str(i==self.current).lower());b.style().unpolish(b);b.style().polish(b)

    def _refresh_nav_icons(self):
        for i,(symbol,_) in enumerate(MENU):
            state = 'active' if i==self.current else ('light' if self.theme=='light' else 'idle')
            self.nav[i].setIcon(QIcon(str(BASE / 'assets' / 'nav' / (symbol+'-'+state+'.svg'))))

    def set_theme(self,theme):
        if theme not in ('light','dark'):
            return
        self.theme=theme
        self.prefs.setValue('theme',self.theme)
        self.apply_theme()

    def refresh_theme_controls(self):
        for name,theme in (('light_theme_button','light'),('dark_theme_button','dark')):
            control=getattr(self,name,None)
            if control is not None:
                control.setObjectName('primary' if self.theme==theme else '')
                control.setEnabled(self.theme!=theme)
                control.style().unpolish(control)
                control.style().polish(control)

    def toggle_theme(self):
        self.set_theme('light' if self.theme=='dark' else 'dark')

    def info(self,name):
        QMessageBox.information(self,'RunDows — Planlandı',f'{name}\n\nBu işlem için arayüz hazır. Gerçek sistem değişikliği sonraki sürümde, önizleme ve kullanıcı onayıyla eklenecek.')

    def title(self,layout,name,desc):
        layout.addWidget(label(name,23,True));layout.addWidget(label(desc,11,muted=True))

    def tile(self,name,desc,action=None,number=None,primary=False,compact=False):
        lay=vbox(5 if compact else 8)
        head=hbox(7 if compact else 9)
        ico=QLabel()
        icon_size=30 if compact else 38
        ico.setPixmap(card_icon(name).pixmap(icon_size,icon_size))
        ico.setFixedSize(34 if compact else 44,34 if compact else 44)
        head.addWidget(ico)
        if compact and action:
            title_button=QPushButton(name)
            title_button.setFlat(True)
            title_button.setCursor(Qt.CursorShape.PointingHandCursor)
            title_button.setStyleSheet('text-align:left; border:none; background:transparent; padding:0; font-weight:600;')
            title_button.clicked.connect(lambda _checked=False: self.switch(action[0]) if isinstance(action,tuple) else action() if callable(action) else self.info(name))
            head.addWidget(title_button,1)
        else:
            head.addWidget(label(name,11 if compact else 12,True),1)
        lay.addLayout(head)
        if number is not None:lay.addWidget(label(number,25,True))
        lay.addWidget(label(desc,9 if compact else 10,muted=True))
        if action and not compact:
            shortcut=button('Aç  →',lambda: self.switch(action[0]) if isinstance(action,tuple) else action() if callable(action) else self.info(name),primary)
            lay.addWidget(shortcut)
        card=panel(lay)
        if compact:
            card.setMaximumHeight(100)
        return card

    def grid(self,layout,items,columns=2):
        grid=QGridLayout();grid.setSpacing(12)
        for i,w in enumerate(items):grid.addWidget(w,i//columns,i%columns)
        layout.addLayout(grid)

    def build_page(self,i,l):
        if i==0:
            self.title(l,'Ana Sayfa',"Windows'un hazır, sen de hazırsın.")
            hero=vbox(4)
            hero.addWidget(label('RunDows Kontrol Merkezi',13,True))
            tools=hbox(6)
            tools.addWidget(button('↻  Sistem özetini yenile',self.refresh_dashboard))
            tools.addWidget(button('İşlem geçmişi  →',lambda:self.switch(8)))
            tools.addWidget(button('Sistem araçları  →',lambda:self.switch(6)))
            tools.addStretch()
            hero.addLayout(tools)
            self.dashboard_last_refresh=label('Sistem özeti henüz yenilenmedi.',10,muted=True)
            hero.addWidget(self.dashboard_last_refresh)
            l.addWidget(panel(hero))
            l.addWidget(label('Hızlı İşlemler',17,True))
            self.grid(l,[self.tile('Program kur','Yazılımları seç ve kuyruğu hazırla',(1,),compact=True),self.tile('Güncellemeleri kontrol et','Yüklü sürümleri karşılaştır',(2,),compact=True),self.tile('Kurulum profili oluştur','Bilgisayar tercihlerini kaydet',(3,),compact=True),self.tile('Dosyaları yedekle','Klasör tercihlerini yönet',(4,),compact=True),self.tile('Sürücüleri kontrol et','Donanım sürücülerini incele',(5,),compact=True),self.tile('Kurulum asistanı','Yeni Windows kurulumunu planla',(7,),compact=True)],3)
            opbox=vbox(6)
            operation_head=hbox(6)
            operation_head.addWidget(label('İşlem Merkezi · Son işlemler',13,True))
            operation_head.addStretch()
            self.operation_expand_toggle=QPushButton('Ayrıntıları aç  ▾')
            self.operation_expand_toggle.setCheckable(True)
            self.operation_expand_toggle.setChecked(False)
            operation_head.addWidget(self.operation_expand_toggle)
            opbox.addLayout(operation_head)
            self.operation_summary=label('',10,muted=True)
            opbox.addWidget(self.operation_summary)
            self.operation_expanded_area=QWidget()
            expanded_layout=vbox(6)
            self.operation_expanded_area.setLayout(expanded_layout)
            self.operation_status_filter=QtComboBox()
            self.operation_status_filter.addItems(['Tümü','Devam eden','Sıradaki','Başarılı','Başarısız','İptal edilen'])
            self.operation_status_filter.currentIndexChanged.connect(self.refresh_operations)
            expanded_layout.addWidget(self.operation_status_filter)
            self.operation_table=self.placeholder_table(['İşlem','Aşama','İlerleme','Sonuç'])
            self.operation_table.setMinimumHeight(90)
            self.operation_table.setMaximumHeight(150)
            self.operation_empty_label=label('Henüz işlem kaydı yok.',10,muted=True)
            expanded_layout.addWidget(self.operation_empty_label)
            expanded_layout.addWidget(self.operation_table)
            self.operation_detail_toggle=QCheckBox('Teknik ayrıntıları göster')
            expanded_layout.addWidget(self.operation_detail_toggle)
            self.operation_detail_text=QTextEdit();self.operation_detail_text.setReadOnly(True)
            self.operation_detail_text.setVisible(False)
            self.operation_detail_text.setMaximumHeight(130)
            expanded_layout.addWidget(self.operation_detail_text)
            self.operation_detail_toggle.toggled.connect(self.operation_detail_text.setVisible)
            self.operation_table.itemSelectionChanged.connect(self.remember_operation_selection)
            actions=hbox()
            actions.addWidget(button('Kaydı kopyala',self.copy_operation_details))
            actions.addWidget(button('Kaydı dışa aktar',self.export_operation_details))
            actions.addStretch();expanded_layout.addLayout(actions)
            self.operation_expanded_area.setVisible(False)
            self.operation_expand_toggle.toggled.connect(self.toggle_operation_details)
            opbox.addWidget(self.operation_expanded_area)
            l.addWidget(panel(opbox))
            l.addWidget(label('Sistem Bilgileri',17,True))
            detail_grid=QGridLayout();detail_grid.setSpacing(9)
            self.dashboard_detail_cards={}
            for j,(key,heading,icon_name) in enumerate([
                ('windows_version','Windows sürümü','Sistem durumu'),
                ('processor','İşlemci','Donanım'),
                ('architecture','Mimari','Sistem durumu'),
                ('memory','Bellek','Sistem durumu'),
                ('disk_detail','Disk','Son yedek'),
                ('winget_detail','Winget','Güncelleme bekleyen'),
            ]):
                content=vbox(5);content.setContentsMargins(12,10,12,10)
                header=hbox(7);symbol=QLabel();symbol.setPixmap(card_icon(icon_name).pixmap(23,23))
                symbol.setFixedSize(26,26);header.addWidget(symbol)
                header.addWidget(label(heading,11,True),1);content.addLayout(header)
                value=label('Kontrol ediliyor…',10,muted=True);value.setWordWrap(True)
                if key=='disk_detail':value.setMinimumHeight(38)
                content.addWidget(value);self.dashboard_detail_cards[key]=value
                detail_grid.addWidget(panel(content),j//3,j%3)
            l.addLayout(detail_grid)
            l.addWidget(button('Tüm sistem ayrıntılarını aç  →',lambda:self.switch(6)))
            l.addWidget(label('Bilgiler yalnızca görüntülenir; donanım ayarları değiştirilmez.',10,muted=True))
        elif i==1:self.installer(l)
        elif i==2:self.updates(l)
        elif i==3:self.profiles(l)
        elif i==4:self.files(l)
        elif i==5:self.drivers(l)
        elif i==6:self.tools(l)
        elif i==7:self.wizard(l)
        elif i==8:self.history(l)
        else:self.settings(l)

    def dashboard_snapshot(self):
        """Read-only local system overview. Never assumes winget is installed."""
        system=f'{platform.system()} {platform.release()} • {platform.machine()}'
        try:
            usage=shutil.disk_usage(Path.home().anchor or str(Path.home()))
            used=usage.used / (1024**3); total=usage.total / (1024**3)
            disk=f'{used:.1f} / {total:.1f} GB (%{usage.used / usage.total * 100:.0f})' if usage.total else 'Bilgi alınamadı'
        except OSError:
            disk='Bilgi alınamadı'
        winget='Hazır' if sys.platform=='win32' and shutil.which('winget') else 'Windows üzerinde bulunamadı' if sys.platform=='win32' else 'Yalnızca Windows'
        events=load_events()
        backups=[e for e in events if 'backup' in str(e.get('type','')).lower() or 'yedek' in str(e.get('type','')).lower()]
        last=backups[0].get('date','')[:16].replace('T',' ') if backups else 'Henüz kayıt yok'
        return {'system':system,'disk':disk,'winget':winget,'backup':last},events[:5]

    def dashboard_memory_text(self):
        if sys.platform!='win32':return 'Yalnızca Windows üzerinde görüntülenir'
        try:
            import ctypes
            class MemoryStatus(ctypes.Structure):
                _fields_=[('dwLength',ctypes.c_ulong),('dwMemoryLoad',ctypes.c_ulong),('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
            status=MemoryStatus();status.dwLength=ctypes.sizeof(status)
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return 'Bilgi alınamadı'
            total=status.ullTotalPhys/(1024**3);used=(status.ullTotalPhys-status.ullAvailPhys)/(1024**3)
            return f'{total:.1f} GB toplam · {used:.1f} GB kullanımda'
        except (OSError,AttributeError,ValueError):return 'Bilgi alınamadı'

    def refresh_dashboard(self):
        if not hasattr(self,'dashboard_last_refresh'):return
        try:
            values,events=self.dashboard_snapshot()
            report=system_report()
            if not hasattr(self,'_home_system_summary'):
                self._home_system_summary=home_system_summary()
            home_summary=self._home_system_summary
            if hasattr(self,'dashboard_detail_cards'):
                detail_values={
                    'windows_version':home_summary.get('windows') or str(report.get('system','—'))+' '+str(report.get('release','')),
                    'processor':cpu_model_summary(windows_cpu_name(report.get('processor') or platform.processor())),
                    'architecture':str(report.get('machine','—')),
                    'memory':self.dashboard_memory_text(),
                    'disk_detail':home_drive_summary(),
                    'winget_detail':values.get('winget','—'),
                }
                for key,widget in self.dashboard_detail_cards.items():
                    widget.setText(detail_values.get(key,'—'))
                    widget.setToolTip(detail_values.get(key,'—'))
            if hasattr(self,'dashboard_last_refresh'):
                self.dashboard_last_refresh.setText(translate('Son kontrol: ',self.language)+datetime.now().strftime('%d.%m.%Y %H:%M')+translate(' · Sistem, disk, Winget ve işlem geçmişi yenilendi.',self.language))
        except (OSError,ValueError,TypeError) as exc:
            self.statusBar().showMessage('Sistem özeti okunamadı: '+str(exc)[:180],7000)

    def installer(self,l):
        self.title(l,'Program Kurucu','Gerekli program önerileri, bilgisayarındaki gerçek yüklü uygulamalar ve çevrimiçi arama sonuçları ayrı gösterilir.')
        mode_row=hbox();mode_row.addWidget(label('Görünüm:',11,True));self.installer_view=QComboBox();self.installer_view.addItems(['Gerekli Programlar','Bilgisayarımda Yüklü Programlar','Arama Sonuçları']);self.installer_view.currentTextChanged.connect(self.change_installer_view);mode_row.addWidget(self.installer_view);mode_row.addStretch();l.addLayout(mode_row)
        self.installer_view_description=label('Gerekli Programlar: yeni kurulan Windows için öneriler. Bunlar bilgisayarında yüklü olduğu anlamına gelmez.',11,muted=True);l.addWidget(self.installer_view_description)
        # Visible only in installed-program inventory: quick switching without re-scanning.
        self.inventory_tabs=QWidget();tabs=hbox(7);tabs.setContentsMargins(0,3,0,3);self.inventory_tabs.setLayout(tabs)
        self.inventory_tab_buttons={}
        for source_key,caption in [('all','Tümü'),('system','Sistem'),('store','Microsoft Store / Appx'),('desktop','Store dışı')]:
            tab=button(caption,lambda _=False,k=source_key:self.set_installed_source_filter(k))
            tab.setObjectName('inventoryTab');tab.setCheckable(True)
            tab.setToolTip('Yüklü uygulamaları yeniden taramadan bu kaynağa göre göster')
            self.inventory_tab_buttons[source_key]=tab;tabs.addWidget(tab)
        tabs.addStretch();l.addWidget(self.inventory_tabs);self.inventory_tabs.setVisible(False)
        self.refresh_inventory_tab_labels()

        bar=hbox();self.search=QLineEdit();self.search.setPlaceholderText('Program ara...');self.search.textChanged.connect(self.refresh_catalog);self.search.returnPressed.connect(lambda: self.search_winget() if self.installer_mode=='Arama Sonuçları' else self.refresh_catalog());bar.addWidget(self.search,1)
        self.cat=QComboBox();self.cat.addItems(['Tüm kategoriler','İnternet','Medya','Araçlar','Geliştirme','Verimlilik','Ofis','Güvenlik','İletişim']);self.cat.currentIndexChanged.connect(self.refresh_catalog);bar.addWidget(self.cat);l.addLayout(bar)
        self.install_help=label('Gerçek kurulum yalnızca Windows üzerinde winget hazırsa ve açık onay verirsen başlar. GitHub ve diğer kaynak sonuçları otomatik kurulmaz.',10,muted=True);l.addWidget(self.install_help)
        self.install_actions=QWidget();icons=hbox();icons.addWidget(button('Tüm kaynaklarda ara',self.search_winget,True));icons.addWidget(button('Winget durumunu denetle',self.check_winget));icons.addWidget(button('Bilgisayarımdaki programları listele',self.open_installed_inventory));icons.addStretch();self.install_actions.setLayout(icons);l.addWidget(self.install_actions)
        self.discovery_panel=QWidget();sources=hbox()
        sources.addWidget(label('Kaynak grubu:',10,True))
        self.discovery_group=QComboBox()
        self.discovery_group.addItems(list(SOURCE_GROUPS))
        self.discovery_group.currentTextChanged.connect(self.refresh_discovery_sources)
        sources.addWidget(self.discovery_group)
        self.discovery_source=QComboBox()
        self.discovery_source.addItems(providers_in_group(self.discovery_group.currentText()))
        self.discovery_source.setToolTip('Winget dışındaki kaynaklar varsayılan tarayıcıda açılır; RunDows bu sitelerden otomatik EXE kurmaz.')
        sources.addWidget(self.discovery_source,1)
        sources.addWidget(button('Kaynakta ara ↗',self.search_other_sources,True))
        self.discovery_panel.setLayout(sources);l.addWidget(self.discovery_panel);self.discovery_panel.hide()
        self.discovery_help=label('Winget, Store, GitHub ve kuruluysa Chocolatey/Scoop birlikte aranır. Diğer kaynaklar tarayıcıda açılır. Üçüncü taraf sitelerin çalışırlığı/güvenliği doğrulanmamıştır; değiştirilmiş kurucular otomatik indirilmez veya kurulmaz.',10,muted=True);l.addWidget(self.discovery_help);self.discovery_help.hide()
        self.installed_note=label('Bu öneri listesi bilgisayarındaki yüklü program listesi değildir. Yüklüleri görmek için üstten ilgili görünümü seç.',10,muted=True);l.addWidget(self.installed_note)
        self.remote_note=label('Program adını yazıp Enter’a bas: kaynaklar tek listede gösterilir.',10,muted=True);l.addWidget(self.remote_note)
        filter_row=hbox(); filter_row.addWidget(label('Sonuçları göster:',10,True))
        self.source_filter=QComboBox()
        self.source_filter.addItems(['Tüm kaynaklar','Winget','Microsoft Store','GitHub','Chocolatey','Scoop'])
        self.source_filter.currentIndexChanged.connect(self.refresh_catalog)
        filter_row.addWidget(self.source_filter)
        filter_row.addStretch()
        self.source_filter_panel=QWidget();self.source_filter_panel.setLayout(filter_row);l.addWidget(self.source_filter_panel);self.source_filter_panel.hide()
        self.compare_note=label('Kaynaklar ayrı gösterilir; aynı adlı yazılımlar otomatik olarak eşdeğer kabul edilmez.',10,muted=True)
        l.addWidget(self.compare_note)
        self.catalog=QTableWidget();self.catalog.setColumnCount(6);self.catalog.setHorizontalHeaderLabels(['Seç','Logo','Program','Yayıncı','Paket kimliği / Sürüm','Kaynak / Bağlantı']);self.catalog.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeMode.Stretch)
        self.catalog.setColumnHidden(1,True);self.catalog.setIconSize(QSize(36,36));self.catalog.setAlternatingRowColors(True);self.catalog.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers);self.catalog.verticalHeader().hide();self.catalog.setMinimumHeight(420);l.addWidget(self.catalog)
        row=hbox();self.count=label('0 program seçildi',11,True);row.addWidget(self.count);row.addStretch();row.addWidget(button('Seçimleri temizle',self.clear_selected));self.refresh_installed_button=button('Listeyi yenile',self.scan_catalog_installed);row.addWidget(self.refresh_installed_button);self.refresh_installed_button.setVisible(False);self.remove_installed_button=button('Seçili programı kaldır',self.uninstall_selected_installed);row.addWidget(self.remove_installed_button);self.remove_installed_button.setVisible(False);self.catalog_install_button=button('Seçilen Winget paketlerini kur  →',self.preview_install,True);row.addWidget(self.catalog_install_button);l.addLayout(row);self.refresh_catalog()
        l.addWidget(label('İçe aktarılan profilde katalog dışı paketler varsa seçili sayısına dâhildir; kurulumdan önce tüm kimlikler onay ekranında listelenir.',10,muted=True))

    def refresh_catalog(self,*_):
        if self.installer_mode=='Bilgisayarımda Yüklü Programlar':
            return self.render_installed_inventory()
        self.catalog.setHorizontalHeaderLabels(['Seç','Logo','Program','Yayıncı','Paket kimliği / Sürüm','Kaynak / Bağlantı'])
        term=self.search.text().casefold();cat=self.original_combo_text(self.cat)
        rows=[p for p in (CATALOG if self.installer_mode=='Gerekli Programlar' else []) if (term in p[0].casefold() or term in p[1].casefold() or term in p[2].casefold()) and (cat=='Tüm kategoriler' or p[3]==cat)]
        if self.installer_mode=='Arama Sonuçları' and cat=='Tüm kategoriler' and self.remote_query.casefold()==term and term:
            known={p[2] for p in rows}
            rows += [p for p in self.remote_items if p[2] not in known]
        github_rows = self.github_items if self.installer_mode=='Arama Sonuçları' and cat=='Tüm kategoriler' and term and self.remote_query.casefold()==term else []
        other_rows = self.extra_source_items if self.installer_mode=='Arama Sonuçları' and cat=='Tüm kategoriler' and term and self.remote_query.casefold()==term else []
        chosen = self.source_filter.currentText() if self.source_filter else 'Tüm kaynaklar'
        if chosen != 'Tüm kaynaklar':
            if chosen != 'Winget': rows=[]
            if chosen != 'GitHub': github_rows=[]
            other_rows=[entry for entry in other_rows if entry.get('source')==chosen]
        view_items = ([{'name': r[0], 'source':'winget'} for r in rows]
                      + [{'name':r['name'], 'source':'GitHub'} for r in github_rows]
                      + [{'name':r['name'], 'source':r['source']} for r in other_rows])
        matches = [values for values in comparison_groups(view_items).values() if len({v['source'] for v in values}) > 1]
        if self.source_filter:
            self.compare_note.setText(translate(f'{len(view_items)} sonuç · {len(matches)} aynı adla farklı kaynak eşleşmesi. Kaynak kimlikleri korunur; güvenlik veya sürüm eşitliği garanti edilmez.',self.language))
        official_rows=[entry for entry in OFFICIAL_DOWNLOADS
                       if entry[0].casefold() not in {p[0].casefold() for p in CATALOG}
                       and self.installer_mode=='Gerekli Programlar'
                       and (not term or term in (entry[0]+' '+entry[1]).casefold())
                       and (cat=='Tüm kategoriler' or cat==entry[3])]
        self.catalog.setRowCount(len(rows)+len(github_rows)+len(other_rows)+len(official_rows))
        for i,(name,publisher,pid,category) in enumerate(rows):
            check=QCheckBox();check.setChecked(pid in self.selected or pid in self.extra_packages);check.setEnabled(pid not in self.installed_catalog_ids);check.setToolTip('Zaten yüklü' if pid in self.installed_catalog_ids else 'Kurulum için seç');check.toggled.connect(lambda state,k=pid:self.select_pid(k,state))
            wrap=QWidget();wlay=QHBoxLayout(wrap);wlay.setContentsMargins(10,0,0,0);wlay.addWidget(check);wlay.addStretch();self.catalog.setCellWidget(i,0,wrap)
            for j,value in enumerate(((name+'  ✓ Yüklü') if pid in self.installed_catalog_ids else name,publisher,pid),start=2):self.catalog.setItem(i,j,QTableWidgetItem(value))
            self.catalog.item(i,2).setIcon(package_icon(pid,name))
            self.catalog.setItem(i,5,QTableWidgetItem(translate(source_classification('winget'),self.language)))
            self.catalog.setRowHeight(i,47)
        for offset,repo in enumerate(github_rows):
            index=len(rows)+offset
            self.catalog.setItem(index,0,QTableWidgetItem('—'))
            self.catalog.item(index,0).setToolTip('GitHub projesi; doğrulanmış Winget paket kimliği yok. Otomatik kurulum desteklenmez.')
            repo_name=QTableWidgetItem(repo['name']);repo_name.setIcon(package_icon(repo['name'],repo['name'].split('/')[-1],'GitHub'));self.catalog.setItem(index,2,repo_name)
            self.catalog.setItem(index,3,QTableWidgetItem('GitHub · proje'))
            self.catalog.setItem(index,4,QTableWidgetItem('Kurulum doğrulanmadı'))
            open_button=button('Projeyi aç ↗',lambda checked=False,url=repo['url']:QDesktopServices.openUrl(QUrl(url)))
            open_button.setToolTip(repo['description'] or 'GitHub deposunu tarayıcıda incele')
            self.catalog.setCellWidget(index,5,open_button)
            self.catalog.setRowHeight(index,47)
        for offset,entry in enumerate(other_rows):
            index=len(rows)+len(github_rows)+offset
            self.catalog.setItem(index,0,QTableWidgetItem('—'))
            self.catalog.item(index,0).setToolTip('Dış kaynak bağlantısı; RunDows üzerinden otomatik kurulum desteklenmez.')
            entry_name=QTableWidgetItem(entry['name']);entry_name.setIcon(package_icon(entry['id'],entry['name'],entry['source']));self.catalog.setItem(index,2,entry_name)
            self.catalog.setItem(index,3,QTableWidgetItem(entry['source']))
            self.catalog.setItem(index,4,QTableWidgetItem(entry['id']))
            action=button('Kaynakta aç ↗',lambda checked=False,url=entry['url']:QDesktopServices.openUrl(QUrl(url)))
            action.setToolTip(source_classification(entry['source']) + '. Otomatik kurulum yapılmaz.')
            self.catalog.setCellWidget(index,5,action)
            self.catalog.setRowHeight(index,47)
        for offset,(name,publisher,url,category) in enumerate(official_rows):
            index=len(rows)+len(github_rows)+len(other_rows)+offset
            self.catalog.setItem(index,0,QTableWidgetItem('—'))
            self.catalog.item(index,0).setToolTip('Resmî geliştirici sayfası; Winget üzerinden kurulmaz.')
            item=QTableWidgetItem(name);item.setIcon(package_icon(name,name,'official'))
            self.catalog.setItem(index,2,item)
            self.catalog.setItem(index,3,QTableWidgetItem(publisher))
            self.catalog.setItem(index,4,QTableWidgetItem('Resmî indirme sayfası'))
            link=button('Resmî sayfayı aç ↗',lambda checked=False,link=url:QDesktopServices.openUrl(QUrl(link)))
            link.setToolTip('Geliştiricinin sayfasını tarayıcıda açar. Dosya otomatik indirilmez veya çalıştırılmaz.')
            self.catalog.setCellWidget(index,5,link)
            self.catalog.setRowHeight(index,47)
        self.catalog.setColumnWidth(0,42);self.catalog.setColumnWidth(1,53);self.catalog.setColumnWidth(3,145);self.catalog.setColumnWidth(4,205);self.catalog.setColumnWidth(5,158)
        self.update_install_selection_state()

    def update_install_selection_state(self):
        count=len(self.selected)+len(self.extra_packages)
        self.count.setText(f'{count} kurulabilir Winget paketi seçildi')
        if hasattr(self,'catalog_install_button'):
            self.catalog_install_button.setEnabled(count > 0 and self.installer_mode!='Bilgisayarımda Yüklü Programlar')
            self.catalog_install_button.setToolTip(
                'Seçili Winget paketlerini onaylayarak kur' if count else
                'Kurmak için Winget kaynaklı bir paketin Seç kutusunu işaretle. GitHub sonuçları yalnızca proje bağlantısıdır.'
            )

    def search_winget(self):
        term=self.search.text().strip()
        if len(term)<2:
            self.remote_note.setText('Winget araması için en az 2 karakter yaz.')
            return
        if self.remote_search_worker and self.remote_search_worker.isRunning():
            self.remote_note.setText('Bir arama sürüyor; tamamlanınca tekrar deneyebilirsin.')
            return
        self.installer_view.setCurrentText('Arama Sonuçları')
        self.remote_note.setText('Winget, Store, GitHub ve yerel paket yöneticilerinde aranıyor: '+term)
        self.remote_search_worker=self.retain_worker(WingetSearchWorker(term))
        self.remote_search_worker.completed.connect(self.winget_search_finished)
        self.remote_search_worker.start()

    def refresh_discovery_sources(self, group):
        self.discovery_source.clear()
        self.discovery_source.addItems(providers_in_group(group))

    def search_other_sources(self):
        provider=self.discovery_source.currentText()
        if provider=='Winget (uygulama içi)':
            self.search_winget()
            return
        try:
            url=discovery_url(provider,self.search.text())
        except ValueError as exc:
            QMessageBox.information(self,'Arama',str(exc))
            return
        details = (
            "Bu kaynakta değiştirilmiş kurulum dosyaları bulunabilir. Yayıncıyı, dijital imzayı ve dosya güvenliğini doğrula.\n\n"
            if is_external_unverified(provider)
            else "Bağlantı tarayıcıda açılacak. Paket yayıncısını ve indirme adresini doğrula.\n\n"
        )
        choice=QMessageBox.question(
            self,'Dış kaynakta arama', f'{provider} üzerinde arama yapılsın mı?\n\n'+details+url,
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)
        if choice==QMessageBox.StandardButton.Yes:
            if not QDesktopServices.openUrl(QUrl(url)):
                QMessageBox.warning(self,'Bağlantı açılamadı','Bağlantı varsayılan tarayıcıda açılamadı.')

    def winget_search_finished(self,term,items,error,github_items,github_error,extra_items,extra_error):
        if term!=self.search.text().strip():
            self.remote_note.setText('Arama metni değişti. Yeni terimle tekrar arayabilirsin.')
            return
        self.remote_query=term;self.remote_items=items;self.github_items=github_items;self.extra_source_items=extra_items
        self.remote_note.setText(f'{len(items)} winget paketi (kurulabilir), {len(github_items)} GitHub projesi, {len(extra_items)} diğer kaynak sonucu (bağlantı).'
                                 + (f' Winget: {error[:95]}' if error else '')
                                 + (f' GitHub: {github_error[:95]}' if github_error else '')
                                 + (f' Diğer: {extra_error[:120]}' if extra_error else ''))
        self.refresh_catalog()
        self.queue_logos([('winget',p[2],p[0]) for p in items] +
                         [('GitHub',p['name'],p['name'].split('/')[-1]) for p in github_items] +
                         [(p['source'],p['id'],p['name']) for p in extra_items])

    def scan_catalog_installed(self):
        if getattr(self,'catalog_scan_busy',False):return
        if sys.platform!='win32':
            QMessageBox.information(self,'Windows gerekli','Program envanteri yalnızca Windows üzerinde taranabilir.');return
        self.catalog_scan_busy=True
        self.refresh_installed_button.setEnabled(False)
        self.installed_note.setText('Yüklü programlar arka planda taranıyor…')
        worker=FullInventoryWorker()
        self.catalog_scan_worker=worker
        worker.completed.connect(self.catalog_installed_finished)
        def finished():
            self.catalog_scan_busy=False
            self.catalog_scan_worker=None
            self.refresh_installed_button.setEnabled(True)
            worker.deleteLater()
        worker.finished.connect(finished)
        worker.start()

    def original_combo_text(self,combo):
        if combo.currentIndex()<0:
            return ''
        original=combo.itemData(combo.currentIndex(),Qt.ItemDataRole.UserRole + 12)
        return original if isinstance(original,str) else combo.currentText()

    def change_installer_view(self, mode):
        mode=self.original_combo_text(self.installer_view)
        self.installer_mode=mode
        descriptions={
            'Gerekli Programlar':'Yeni kurulan Windows için önerilen yazılımlar. Bu liste bilgisayarında nelerin yüklü olduğunu göstermez.',
            'Bilgisayarımda Yüklü Programlar':'Windows kayıtları ve Microsoft Store/Appx üzerinden taranan yüklü uygulamalar. Kayıtsız taşınabilir programlar listelenmeyebilir.',
            'Arama Sonuçları':'Enter ile Winget, Store, GitHub ve diğer desteklenen kaynaklarda ara; sadece Winget paketleri doğrudan kurulabilir.',
        }
        self.installer_view_description.setText(descriptions.get(mode,''))
        self.inventory_tabs.setVisible(mode=='Bilgisayarımda Yüklü Programlar')
        self.remove_installed_button.setVisible(mode=='Bilgisayarımda Yüklü Programlar')
        self.refresh_installed_button.setVisible(mode=='Bilgisayarımda Yüklü Programlar')
        self.cat.setEnabled(mode!='Bilgisayarımda Yüklü Programlar')
        self.source_filter.setEnabled(mode=='Arama Sonuçları')
        self.install_actions.setVisible(mode!='Bilgisayarımda Yüklü Programlar')
        self.install_help.setVisible(mode!='Bilgisayarımda Yüklü Programlar')
        self.installed_note.setVisible(mode!='Bilgisayarımda Yüklü Programlar')
        self.remote_note.setVisible(mode=='Arama Sonuçları')
        self.discovery_panel.setVisible(mode=='Arama Sonuçları')
        self.discovery_help.setVisible(mode=='Arama Sonuçları')
        self.source_filter_panel.setVisible(mode=='Arama Sonuçları')
        self.cat.setVisible(mode!='Bilgisayarımda Yüklü Programlar')
        if mode=='Bilgisayarımda Yüklü Programlar' and not self.installed_inventory and not self.catalog_scan_busy:
            self.scan_catalog_installed()
        else:self.refresh_catalog()

    def open_installed_inventory(self):
        self.installer_view.setCurrentText('Bilgisayarımda Yüklü Programlar')
        if self.installed_inventory:self.scan_catalog_installed()

    def refresh_inventory_tab_labels(self):
        from rundows.services import installed_source_counts
        totals=installed_source_counts(self.installed_inventory)
        for key,caption in [('all','Tümü'),('system','Sistem'),('store','Microsoft Store / Appx'),('desktop','Store dışı')]:
            b=self.inventory_tab_buttons[key]
            b.setText(f'{caption} ({totals[key]})')
            b.setChecked(key==self.installed_source_filter)
            b.setProperty('active',str(key==self.installed_source_filter).lower())
            b.style().unpolish(b);b.style().polish(b)

    def set_installed_source_filter(self,source_key):
        if source_key not in ('all','system','store','desktop'): return
        self.installed_source_filter=source_key
        self.refresh_inventory_tab_labels()
        if self.installer_mode=='Bilgisayarımda Yüklü Programlar':self.render_installed_inventory()

    def render_installed_inventory(self):
        from rundows.services import filter_installed_inventory, installed_source_kind, display_installed_name, display_installed_publisher, possible_duplicate_names
        term=self.search.text().strip().casefold()
        items=filter_installed_inventory(self.installed_inventory,self.installed_source_filter,term)
        self.visible_installed_inventory=items
        duplicate_names=possible_duplicate_names(self.installed_inventory)
        self.catalog.setHorizontalHeaderLabels(['Seç','Logo','Program','Yayıncı','Sürüm','Kayıt kaynağı'])
        self.catalog.setRowCount(len(items))
        for row,p in enumerate(items):
            self.catalog.setItem(row,0,QTableWidgetItem(''))
            display_name=display_installed_name(p)
            similar=display_name.casefold().replace(' ','') in duplicate_names
            name=QTableWidgetItem(display_name + ('  · Olası tekrar' if similar else ''))
            name.setToolTip('Olası tekrar: kaldırmadan önce kayıtları karşılaştırın.' if similar else p.get('name',''))
            name.setIcon(installed_program_icon(p))
            self.catalog.setItem(row,2,name)
            publisher_item=QTableWidgetItem(display_installed_publisher(p))
            publisher_item.setToolTip(p.get('publisher',''))
            self.catalog.setItem(row,3,publisher_item)
            self.catalog.setItem(row,4,QTableWidgetItem(p.get('version','')))
            kind=installed_source_kind(p)
            group={'system':'Korunan / gizli kayıt','store':'Microsoft Store / Appx','desktop':'Masaüstü kaydı'}[kind]
            source=p.get('source','')
            if source.startswith('Windows kayıtları'):
                detail=source.split('·',1)[-1].strip()
                source_label='Kayıt defteri · '+detail
            elif source.startswith('Microsoft Store / Appx'):
                source_label='Microsoft Store / Appx'
            else:
                source_label=source or 'Bilinmiyor'
            source_item=QTableWidgetItem(source_label)
            source_item.setToolTip(f"Kayıt türü: {group}\\nKaynak: {source}\\nKayıt kimliği: {p.get('id','')}")
            self.catalog.setItem(row,5,source_item)
            self.catalog.setRowHeight(row,45)
        self.catalog.setColumnWidth(0,42);self.catalog.setColumnHidden(1,True)
        self.catalog.setColumnWidth(3,160);self.catalog.setColumnWidth(4,145);self.catalog.setColumnWidth(5,245)
        self.refresh_inventory_tab_labels()
        self.compare_note.setText(f'{len(items)} kayıt gösteriliyor · Toplam {len(self.installed_inventory)} kayıt. Korunan/gizli kayıtlar Windows kayıt bilgilerine göre belirlenir; kesin indirme kaynağını göstermez.')
        self.catalog_install_button.setEnabled(False)
        self.count.setText('Kaldırmak için bir program satırı seçin · Sistem öğeleri korunur')

    def uninstall_selected_installed(self):
        from rundows.services import uninstall_spec
        row=self.catalog.currentRow()
        items=getattr(self,'visible_installed_inventory',[])
        if row<0 or row>=len(items):
            QMessageBox.information(self,'Program seç','Kaldırılacak programı listeden seçin.');return
        item=items[row]
        try:cmd=uninstall_spec(item)
        except ValueError as exc:
            QMessageBox.warning(self,'Kaldırma kullanılamıyor',str(exc));return
        answer=QMessageBox.question(self,'Program kaldırmayı onayla',
            f"{item['name']} kaldırılacak. Programın kendi kaldırma işlemi başlayacak.\n\nDevam edilsin mi?",
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
        if answer!=QMessageBox.StandardButton.Yes:return
        try:
            subprocess.Popen(cmd,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            operation_id=self.operation_begin('uninstall',item['name'])
            self.operation_center.update(operation_id,state='launched',stage='Kaldırıcı açıldı; sonuç Windows üzerinden doğrulanmalı')
            self.refresh_operations()
            save_event('uninstall','Başlatıldı',item['name'])
            self.installed_note.setText('Kaldırıcı başlatıldı. İşlem bittikten sonra Listeyi yenile düğmesine basın.')
            self.statusBar().showMessage('Kaldırma bitince Yüklü Programlar > Listeyi yenile ile envanteri güncelleyin.',10000)
        except OSError as exc:
            QMessageBox.warning(self,'Kaldırıcı başlatılamadı',str(exc))

    def catalog_installed_finished(self,packages,error):
        if error:
            self.installed_note.setText('Tarama başarısız: '+error[:200]);return
        self.installed_inventory=packages
        self._inventory_scanned_once=True
        self.refresh_dashboard()
        self.refresh_inventory_tab_labels()
        self.queue_logos([('installed',str(entry.get('id') or entry.get('name') or ''),str(entry.get('name') or ''))
                          for entry in packages if entry.get('name')])
        self.installed_note.setText(f'{len(packages)} yüklü uygulama kaydı bulundu (Windows kayıtları ve Store/Appx).')
        self.refresh_catalog()

    def download_icons(self):
        if self.icon_worker and self.icon_worker.isRunning():return
        self.icon_worker=self.retain_worker(IconFetcher())
        self.icon_worker.progress.connect(lambda x:self.statusBar().showMessage(x,4000))
        self.icon_worker.done.connect(self.icons_finished)
        self.icon_worker.start()
        self.statusBar().showMessage('Gerçek marka logoları indiriliyor…')

    def icons_finished(self,ok,failed):
        self.refresh_catalog()
        self.statusBar().showMessage(f'{ok} logo hazır, {failed} logo indirilemedi.',10000)
        if failed: QMessageBox.information(self,'Logo durumu',f'{ok} logo hazır. {failed} logo indirilemedi. İnternet bağlantısını kontrol edip tekrar deneyebilirsin.')

    def check_winget(self):
        if sys.platform!='win32': QMessageBox.information(self,'Winget','Winget kurulumu yalnızca Windows üzerinde kullanılabilir.');return False
        try:
            result=subprocess.run(['winget','--version'],capture_output=True,text=True,timeout=12,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if result.returncode:raise OSError(result.stderr.strip() or 'winget çalışmadı')
            QMessageBox.information(self,'Winget',f'Winget hazır: {result.stdout.strip()}')
            return True
        except (OSError,subprocess.TimeoutExpired) as exc:
            QMessageBox.warning(self,'Winget bulunamadı','Windows App Installer / winget gerekli.\n'+str(exc));return False

    def select_pid(self,pid,state):
        target=self.selected if pid in {p[2] for p in CATALOG} else self.extra_packages
        (target.add if state and pid not in self.installed_catalog_ids else target.discard)(pid);self.update_install_selection_state()

    def clear_selected(self):self.selected.clear();self.extra_packages.clear();self.refresh_catalog()

    def preview_install(self):
        if not (self.selected or getattr(self, 'extra_packages', set())):QMessageBox.information(self,'RunDows','Kurulum için Winget kaynağından bir paket seç. GitHub projeleri ve dış kaynak bağlantıları doğrudan kurulamaz.');return
        if sys.platform!='win32':QMessageBox.warning(self,'Windows gerekli','Kurulum yalnızca Windows üzerinde çalışır.');return
        if getattr(self,'_install_busy',False):return
        ids=sorted((self.selected | getattr(self, 'extra_packages', set())) - self.installed_catalog_ids)
        if not ids:QMessageBox.information(self,'RunDows','Seçilen paketler zaten yüklü.');return
        lines='\n'.join(f'• {next((row[0] for row in CATALOG if row[2]==pid),pid)}  ({pid})' for pid in ids)
        response=QMessageBox.question(self,'Kurulumu onayla',f'{len(ids)} paket winget kullanılarak kurulacak:\n\n{lines}\n\nBazı paketler yönetici izni isteyebilir. Devam edilsin mi?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
        if response != QMessageBox.StandardButton.Yes:return
        self.install_dialog=QDialog(self);self.install_dialog.setWindowTitle('RunDows — Kurulum Kuyruğu');self.install_dialog.resize(730,490)
        box=QVBoxLayout(self.install_dialog);self.install_label=label('Kurulum başlıyor…',12,True);box.addWidget(self.install_label)
        self.install_progress=QProgressBar();self.install_progress.setRange(0,len(ids));box.addWidget(self.install_progress)
        self.install_log=QTextEdit();self.install_log.setReadOnly(True);box.addWidget(self.install_log)
        self.install_fallback_box=QWidget();self.install_fallback_layout=vbox(5)
        self.install_fallback_box.setLayout(self.install_fallback_layout)
        self.install_fallback_box.hide();box.addWidget(self.install_fallback_box)
        self.install_cancel_btn=button('Kurulumu durdur',self.cancel_install);box.addWidget(self.install_cancel_btn)
        self._install_busy=True
        self._install_operation_id=self.operation_begin('install',f'{len(ids)} program kurulumu')
        self.last_failed_installs=[]
        self.installer_worker=InstallWorker(ids);self.installer_worker.output.connect(lambda line:self.install_log.append(redact(line)))
        self.installer_worker.output.connect(lambda line:self.operation_log_line(self._install_operation_id,line))
        self.installer_worker.progress.connect(self.on_install_progress)
        self.installer_worker.package_result.connect(self.show_install_package_result)
        self.installer_worker.failed_packages.connect(self.show_failed_install_links)
        self.installer_worker.completed.connect(self.install_finished)
        worker=self.installer_worker
        def finished():
            self._install_busy=False
            self.installer_worker=None
            worker.deleteLater()
        worker.finished.connect(finished)
        self.install_dialog.finished.connect(lambda _:self.cancel_install())
        self.queue_operation_worker(self._install_operation_id,self.installer_worker)
        self.install_dialog.show()

    def on_install_progress(self,n,total,pid):
        self.install_progress.setValue(n-1)
        self.install_label.setText(f'{n}/{total}: {pid} kuruluyor…')
        self.operation_center.update(self._install_operation_id,stage=f'{n}/{total}: {pid}',percent=round(100*(n-1)/max(1,total)))
        self.refresh_operations()

    def operation_log_line(self,operation_id,line):
        self.operation_center.log(operation_id,line)
        self.refresh_operation_details()

    def cancel_install(self):
        if getattr(self,'_install_busy',False) and self.installer_worker:
            if self.operation_queue.cancel_pending(self._install_operation_id):
                self.installer_worker.abort=True
                self.install_finished(0,0)
                self._install_busy=False
                self.installer_worker.deleteLater()
                self.installer_worker=None
                self.install_cancel_btn.setEnabled(False)
                return
            self.installer_worker.cancel();self.install_label.setText(translate('Durdurma isteği gönderildi…',self.language))
            self.operation_center.update(self._install_operation_id,state='cancelling',stage='İptal isteği gönderildi')
            self.refresh_operations()
            self.install_cancel_btn.setEnabled(False)

    def show_install_package_result(self,number,pid,succeeded):
        self.install_progress.setValue(number)
        name=next((item[0] for item in CATALOG if item[2]==pid),pid)
        state=translate('Başarılı' if succeeded else 'Başarısız',self.language)
        symbol='✓' if succeeded else '✕'
        self.install_log.append(f'{symbol}  {number}. {name} — {state}')

    def show_failed_install_links(self,failed_ids):
        links=[(next((item[0] for item in CATALOG if item[2]==pid),pid),WINGET_FALLBACK_PAGES[pid])
               for pid in failed_ids if pid in WINGET_FALLBACK_PAGES]
        self.last_failed_installs=list(failed_ids)
        if failed_ids:
            self.install_log.append(translate('Kurulamayan paketler: ',self.language)+', '.join(failed_ids))
        if not links:return
        self.install_fallback_layout.addWidget(label('Kurulamayan programlar · Resmî indirme sayfaları',12,True))
        for name,url in links:
            self.install_fallback_layout.addWidget(
                button(name+' — Resmî sayfayı aç ↗',
                       lambda _checked=False,link=url:QDesktopServices.openUrl(QUrl(link))))
        self.install_fallback_box.show()
        self.install_log.append('Kurulamayan paketler için resmî indirme bağlantıları sunuldu. İndirme ve kurulum otomatik başlatılmaz.')

    def install_finished(self,success,failure):
        self.install_cancel_btn.setEnabled(False)
        aborted=bool(self.installer_worker and self.installer_worker.abort)
        if failure==0 and not aborted:
            clear_owned_downloads(USER_DIR / 'temp-downloads')
        self.install_progress.setValue(min(self.install_progress.maximum(),success+failure))
        self.install_label.setText(operation_result(success,failure,aborted,self.language))
        self.install_log.append('\n'+translate('SONUÇ: ',self.language)+operation_result(success,failure,aborted,self.language))
        self.operation_finish(self._install_operation_id,success,failure,aborted)
        USER_DIR.mkdir(parents=True,exist_ok=True)
        with (USER_DIR/'install-history.jsonl').open('a',encoding='utf-8') as fh:
            fh.write(json.dumps({'date':datetime.now().astimezone().isoformat(),'success':success,'failure':failure,'cancelled':aborted,'packages':self.installer_worker.ids,'failed_packages':getattr(self,'last_failed_installs',[])},ensure_ascii=False)+'\n')
        if success and not aborted and hasattr(self,'refresh_installed_button'):
            self.install_log.append('Yüklü program listesi arka planda yenileniyor…')
            self.scan_catalog_installed()

    def updates(self,l):
        self.title(l,'Güncelleme Merkezi','Winget ile güncellemeleri tara, filtrele ve seçerek yükle.')
        row=hbox();self.upgrade_scan_btn=button('↻  Güncellemeleri tara',self.scan_updates);row.addWidget(self.upgrade_scan_btn)
        self.upgrade_all_btn=button('Tümünü seç',self.toggle_all_visible_upgrades);row.addWidget(self.upgrade_all_btn)
        self.upgrade_start_btn=button('Seçilenleri güncelle',self.preview_upgrade,True);row.addWidget(self.upgrade_start_btn);row.addStretch();l.addLayout(row)
        searchrow=hbox();searchrow.addWidget(label('Program filtrele:',11,True))
        self.upgrade_search=QLineEdit();self.upgrade_search.setPlaceholderText('Program adı veya paket kimliği...');self.upgrade_search.textChanged.connect(self.render_upgrades);self.upgrade_search.returnPressed.connect(self.search_updates_on_enter);searchrow.addWidget(self.upgrade_search,1);l.addLayout(searchrow)
        self.upgrade_status=label('Tarama yapılmadı. Programları görmek için “Güncellemeleri tara” düğmesine bas.',13,True);self.upgrade_status.setObjectName('upgradeCount');l.addWidget(self.upgrade_status)
        self.upgrades_table=self.placeholder_table(['Seç','Program','Paket kimliği','Mevcut sürüm','Yeni sürüm'])
        self.upgrades_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.upgrades_table.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeMode.Stretch)
        self.upgrades_table.verticalHeader().hide()  # Toplam sonuç sayısı üstte; satır numaraları gereksiz.
        self.upgrades_table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Fixed)
        self.upgrades_table.setColumnWidth(0,54)
        self.upgrades_table.setIconSize(QSize(27,27))
        self.upgrades_table.setMinimumHeight(240);l.addWidget(self.upgrades_table)
        l.addWidget(label('Not: Yalnızca winget tarafından tanınan ve güvenilir biçimde ayrıştırılabilen paketler listelenir. Güncelleme başlamadan önce onay istenir.',10,muted=True))
        self.upgrade_panel=panel(vbox(7))
        self.upgrade_panel_layout=self.upgrade_panel.layout()
        self.upgrade_panel_layout.addWidget(label('Güncelleme işlemi',15,True))
        self.upgrade_label=label('Henüz işlem başlatılmadı.',11,True)
        self.upgrade_panel_layout.addWidget(self.upgrade_label)
        self.upgrade_stage_label=label('Hazır',10,muted=True)
        self.upgrade_panel_layout.addWidget(self.upgrade_stage_label)
        progress_head=hbox(8)
        self.upgrade_percent_label=label('%0',19,True)
        progress_head.addWidget(self.upgrade_percent_label)
        self.upgrade_progress_caption=label('Genel işlem ilerlemesi · aşama tahmini',10,muted=True)
        progress_head.addWidget(self.upgrade_progress_caption)
        progress_head.addStretch()
        self.upgrade_panel_layout.addLayout(progress_head)
        self.upgrade_progress=QProgressBar();self.upgrade_progress.setRange(0,100)
        self.upgrade_progress.setTextVisible(False)
        self.upgrade_progress.setAccessibleName('Tahmini toplam güncelleme ilerlemesi')
        self.upgrade_panel_layout.addWidget(self.upgrade_progress)
        self.upgrade_download_label=label('İndirme: veri bekleniyor · gerçek aktarım yüzdesi henüz yok',10,muted=True)
        self.upgrade_panel_layout.addWidget(self.upgrade_download_label)
        self.upgrade_activity_header=label('İşlem günlüğü',11,True)
        self.upgrade_panel_layout.addWidget(self.upgrade_activity_header)
        self.upgrade_activity=QTextEdit();self.upgrade_activity.setReadOnly(True)
        self.upgrade_activity.setMinimumHeight(68);self.upgrade_activity.setMaximumHeight(82)
        self.upgrade_panel_layout.addWidget(self.upgrade_activity)
        self.upgrade_log=QTextEdit();self.upgrade_log.setReadOnly(True)
        self.upgrade_log.setFixedHeight(105)
        self.upgrade_log.setVisible(False)
        self.upgrade_panel_layout.addWidget(self.upgrade_log)
        commands=hbox()
        self.upgrade_activity_toggle_btn=button('İşlem günlüğünü gizle',self.toggle_upgrade_activity)
        commands.addWidget(self.upgrade_activity_toggle_btn)
        self.upgrade_copy_btn=button('Günlüğü kopyala',self.copy_upgrade_activity)
        commands.addWidget(self.upgrade_copy_btn)
        self.retry_failed_btn=button('Başarısızları yeniden dene',self.retry_failed_upgrades)
        self.retry_failed_btn.setEnabled(False)
        commands.addWidget(self.retry_failed_btn)
        self.upgrade_cancel_btn=button('Durdur',self.cancel_upgrade)
        self.upgrade_cancel_btn.setEnabled(False);commands.addWidget(self.upgrade_cancel_btn)
        self.upgrade_toggle_btn=button('Teknik bilgiler',self.toggle_upgrade_details)
        commands.addWidget(self.upgrade_toggle_btn)
        commands.addStretch();self.upgrade_panel_layout.addLayout(commands)
        self.upgrade_panel.hide();l.addWidget(self.upgrade_panel)


    def search_updates_on_enter(self):
        """Enter filters existing scan results; fetch results if never scanned."""
        if getattr(self,'_upgrade_scan_busy',False):
            return
        if not getattr(self, 'upgrades_scanned_once', False):
            self.scan_updates()
            return
        self.render_upgrades()
        count = self.upgrades_table.rowCount()
        query = self.upgrade_search.text().strip()
        self.upgrade_status.setText(
            f'“{query}” için {count} eşleşen güncelleme.' if query
            else f'{count} güncellenebilir paket listeleniyor.'
        )

    def scan_updates(self):
        if sys.platform!='win32':QMessageBox.warning(self,'Windows gerekli','Winget taraması yalnızca Windows üzerinde çalışır.');return
        if getattr(self,'_upgrade_scan_busy',False) or getattr(self,'_upgrade_busy',False):return
        self._upgrade_scan_busy=True
        self.upgrade_status.setText('Güncellemeler taranıyor…')
        self.set_upgrade_busy(True)
        worker=UpgradeScanWorker()
        self.scan_worker=worker
        worker.completed.connect(self.show_scan_results)
        def finished():
            self._upgrade_scan_busy=False
            self.scan_worker=None
            worker.deleteLater()
            self.set_upgrade_busy(False)
            failed=set(getattr(self,'last_failed_upgrades',[]))
            available={item['id'] for item in getattr(self,'available_upgrades',[])}
            self.retry_failed_btn.setEnabled(bool(failed & available))
        worker.finished.connect(finished)
        worker.start()

    def show_scan_results(self,items,error):
        self.set_upgrade_busy(False)
        if error:
            self.upgrade_status.setText('Tarama başarısız: '+str(error)[:250]+' · Önceki başarılı tarama sonuçları korunuyor.')
            self.refresh_dashboard()
            return
        self.upgrades_scanned_once=True;self.available_upgrades=items;self.selected_upgrades.clear();self.render_upgrades()
        self.queue_logos([('winget',item['id'],item['name']) for item in items])
        self.upgrade_status.setText(translate(('Tarama hatası: '+error) if error else (f'{len(items)} güncellenebilir paket bulundu.' if items else 'Winget tarafından listelenen güncelleme bulunamadı.'),self.language))
        self.refresh_dashboard()

    def set_upgrade_busy(self,busy):
        active=bool(busy or getattr(self,'_upgrade_scan_busy',False) or getattr(self,'_upgrade_busy',False))
        for name in ('upgrade_scan_btn','upgrade_all_btn','upgrade_start_btn'):
            if hasattr(self,name):getattr(self,name).setEnabled(not active)

    def visible_upgrades(self):
        """Return only currently filtered update entries."""
        query=self.upgrade_search.text().casefold().strip() if hasattr(self,'upgrade_search') else ''
        return [item for item in self.available_upgrades
                if not query or query in (item['name']+' '+item['id']).casefold()]

    def update_upgrade_selection_buttons(self):
        visible_ids={item['id'] for item in self.visible_upgrades()}
        all_visible_selected=bool(visible_ids) and visible_ids.issubset(self.selected_upgrades)
        self.upgrade_all_btn.setText('Seçimi kaldır' if all_visible_selected else 'Tümünü seç')
        self.upgrade_all_btn.setEnabled(bool(visible_ids) and
                                        not getattr(self,'_upgrade_scan_busy',False) and
                                        not getattr(self,'_upgrade_busy',False))
        self.upgrade_start_btn.setText(f'Seçilenleri güncelle ({len(self.selected_upgrades)})')

    def render_upgrades(self):
        table=self.upgrades_table;table.setRowCount(0)
        visible=self.visible_upgrades()
        for i,item in enumerate(visible):
            table.insertRow(i)
            check=QCheckBox();check.setObjectName('upgradeSelect')
            check.setStyleSheet('QCheckBox::indicator {width:19px; height:19px;}')
            check.setChecked(item['id'] in self.selected_upgrades)
            check.toggled.connect(lambda state,pid=item['id']:self.toggle_upgrade(pid,state))
            selection_cell=QWidget();selection_layout=QHBoxLayout(selection_cell)
            selection_layout.setContentsMargins(0,0,0,0)
            selection_layout.addStretch();selection_layout.addWidget(check);selection_layout.addStretch()
            table.setCellWidget(i,0,selection_cell)
            name_cell=QTableWidgetItem(item['name'])
            name_cell.setIcon(package_icon(item['id'],item['name']))
            table.setItem(i,1,name_cell)
            for j,key in enumerate(('id','current','available'),2):
                cell=QTableWidgetItem(item[key])
                if key=='available':
                    cell.setForeground(QColor('#15975b' if self.theme=='light' else '#61df9a'))
                    font=cell.font();font.setBold(True);cell.setFont(font)
                table.setItem(i,j,cell)
            table.setRowHeight(i,40)
        self.update_upgrade_selection_buttons()

    def toggle_upgrade(self,pid,checked):
        (self.selected_upgrades.add if checked else self.selected_upgrades.discard)(pid)
        self.update_upgrade_selection_buttons()

    def toggle_all_visible_upgrades(self):
        visible_ids={item['id'] for item in self.visible_upgrades()}
        if not visible_ids:return
        if visible_ids.issubset(self.selected_upgrades):
            self.selected_upgrades.difference_update(visible_ids)
        else:
            self.selected_upgrades.update(visible_ids)
        self.render_upgrades()

    def select_all_upgrades(self):
        """Compatibility action: select the currently visible packages."""
        self.selected_upgrades.update(item['id'] for item in self.visible_upgrades())
        self.render_upgrades()

    def clear_upgrades(self):
        self.selected_upgrades.clear();self.render_upgrades()

    def preview_upgrade(self):
        ids=sorted(self.selected_upgrades)
        if not ids:QMessageBox.information(self,'RunDows','Önce güncellenecek programları seç veya tarama yap.');return
        if sys.platform!='win32':return
        if getattr(self,'_upgrade_busy',False):return
        desc='\n'.join('• '+next((i['name']+' ('+i['current']+' → '+i['available']+')' for i in self.available_upgrades if i['id']==pid),pid) for pid in ids)
        response=QMessageBox.question(self,'Güncellemeleri onayla',f'{len(ids)} paket güncellenecek:\n\n{desc}\n\nBazı paketler yönetici izni isteyebilir. Devam edilsin mi?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
        if response!=QMessageBox.StandardButton.Yes:return
        self.upgrade_panel.show()
        self.upgrade_progress.setValue(0)
        self.upgrade_percent_label.setText('%0')
        self.upgrade_progress_caption.setText(f'0/{len(ids)} paket · aşama tahmini')
        self.upgrade_label.setText(f'0/{len(ids)} paket tamamlandı')
        self.upgrade_stage_label.setText('Başlatılıyor · aşama yüzdeleri tahminidir')
        self.upgrade_log.clear()
        self.upgrade_log.hide()
        self.upgrade_toggle_btn.setText('Teknik bilgiler')
        self.upgrade_activity.clear()
        self.upgrade_activity.show()
        self.upgrade_activity_header.show()
        self.upgrade_activity_toggle_btn.setText('İşlem günlüğünü gizle')
        self.upgrade_download_label.setText('İndirme: veri bekleniyor · gerçek aktarım yüzdesi henüz yok')
        self.upgrade_cancel_btn.setEnabled(True)
        self.retry_failed_btn.setEnabled(False)
        self.last_failed_upgrades=[]
        self._upgrade_operation_id=self.operation_begin('upgrade',f'{len(ids)} program güncellemesi')
        self._upgrade_total=len(ids);self._upgrade_stage_percent=0;self._upgrade_current=0
        self.upgrade_worker=UpgradeWorker(ids)
        self.upgrade_worker.output.connect(lambda line:self.upgrade_log.append(redact(line)))
        self.upgrade_worker.output.connect(lambda line:self.operation_log_line(self._upgrade_operation_id,line))
        self.upgrade_worker.output.connect(self.on_upgrade_output)
        self.upgrade_worker.progress.connect(self.on_upgrade_progress)
        self.upgrade_worker.failures.connect(self.record_upgrade_failures)
        self.upgrade_worker.completed.connect(self.upgrade_finished)
        worker=self.upgrade_worker
        def finished():
            self._upgrade_busy=False
            self.upgrade_worker=None
            worker.deleteLater()
            self.set_upgrade_busy(False)
            self.scan_updates()
        worker.finished.connect(finished)
        self._upgrade_busy=True
        self.set_upgrade_busy(True)
        self.queue_operation_worker(self._upgrade_operation_id,worker)

    def record_upgrade_failures(self,package_ids):
        self.last_failed_upgrades=list(dict.fromkeys(package_ids))
        self.retry_failed_btn.setEnabled(False)

    def retry_failed_upgrades(self):
        if getattr(self,'_upgrade_busy',False) or getattr(self,'_upgrade_scan_busy',False):
            return
        previous=getattr(self,'last_failed_upgrades',[])
        available={item['id'] for item in getattr(self,'available_upgrades',[])}
        valid=list(dict.fromkeys(pid for pid in previous if pid in available))
        if not valid:
            QMessageBox.information(self,'Yeniden deneme',
                'Başarısız paketler güncel tarama listesinde yok. Önce güncellemeleri tekrar tara.')
            return
        self.selected_upgrades=set(valid)
        self.preview_upgrade()

    def copy_upgrade_activity(self):
        """Copy the readable activity timeline even when it has auto-collapsed."""
        contents=self.upgrade_activity.toPlainText()
        if contents.strip():
            QApplication.clipboard().setText(contents)
            self.statusBar().showMessage('İşlem günlüğü panoya kopyalandı.',4000)
        else:
            self.statusBar().showMessage('Kopyalanacak işlem günlüğü yok.',4000)

    def toggle_upgrade_activity(self):
        shown=not self.upgrade_activity.isVisible()
        self.upgrade_activity.setVisible(shown)
        self.upgrade_activity_header.setVisible(shown)
        self.upgrade_activity_toggle_btn.setText('İşlem günlüğünü gizle' if shown else 'İşlem günlüğünü göster')

    def toggle_upgrade_details(self):
        shown=not self.upgrade_log.isVisible()
        self.upgrade_log.setVisible(shown)
        self.upgrade_toggle_btn.setText('Teknik bilgileri gizle' if shown else 'Teknik bilgiler')

    def on_upgrade_progress(self, index, total, pid):
        self._upgrade_current=index
        self._upgrade_stage_percent=0
        self.upgrade_label.setText(f'{index}/{total}: {pid}')
        self.upgrade_activity.append(f'[{index}/{total}] {pid} · Güncelleme başlatılıyor')
        self.upgrade_download_label.setText('İndirme: henüz ölçülen aktarım yüzdesi yok')
        self.operation_center.update(self._upgrade_operation_id,stage=f'{index}/{total}: {pid}',percent=round(100*(index-1)/max(1,total)))
        self.refresh_operations()
        self.upgrade_stage_label.setText(translate('Aranıyor · aşama tahmini',self.language))
        percent=round(100*(index-1)/total)
        self.upgrade_progress.setValue(percent)
        self.upgrade_percent_label.setText(f'%{percent}')
        self.upgrade_progress_caption.setText(f'{index}/{total} paket · aşama tahmini')

    def on_upgrade_output(self, line):
        event=upgrade_event(line)
        if event:
            kind,message=event
            self.upgrade_activity.append(format_upgrade_event(kind,message))
            if kind=='failure':
                self.upgrade_stage_label.setText(translate('Başarısız',self.language)+' · '+message)
        transfer=visible_download_progress(line)
        if transfer is not None:
            self.upgrade_download_label.setText(f'İndirme: %{transfer} (Winget tarafından bildirildi)')
        stage=upgrade_stage(line)
        if not stage:return
        name,percentage=stage
        if name!='Hata':
            self.upgrade_stage_label.setText(translate(name,self.language)+ (translate(' · aşama tahmini',self.language) if percentage is not None and percentage<100 else ''))
        elif not event or event[0]!='failure':
            self.upgrade_stage_label.setText(translate('Hata',self.language)+' · Teknik günlüğü inceleyin')
        self.operation_center.update(self._upgrade_operation_id,stage=name)
        if percentage is not None:
            self._upgrade_stage_percent=max(self._upgrade_stage_percent,percentage)
            total=max(1,getattr(self,'_upgrade_total',1))
            current=max(1,getattr(self,'_upgrade_current',1))
            percent=round(100*((current-1)+self._upgrade_stage_percent/100)/total)
            self.upgrade_progress.setValue(percent)
            self.upgrade_percent_label.setText(f'%{percent}')
            self.operation_center.update(self._upgrade_operation_id,percent=percent)
        self.refresh_operations()

    def cancel_upgrade(self):
        if self.upgrade_worker and self.operation_queue.cancel_pending(self._upgrade_operation_id):
            self.upgrade_worker.abort=True
            self.upgrade_finished(0,0,True)
            self._upgrade_busy=False
            self.upgrade_worker.deleteLater()
            self.upgrade_worker=None
            self.set_upgrade_busy(False)
            return
        if self.upgrade_worker and self.upgrade_worker.isRunning():
            self.upgrade_worker.cancel()
            self.upgrade_label.setText(translate('Durdurma isteği gönderildi…',self.language))
            self.operation_center.update(self._upgrade_operation_id,state='cancelling',stage='İptal isteği gönderildi')
            self.refresh_operations()

    def upgrade_finished(self,ok,failed,aborted):
        if failed==0 and not aborted:
            clear_owned_downloads(USER_DIR / 'temp-downloads')
        self.upgrade_cancel_btn.setEnabled(False)
        if not aborted and not failed:
            self.upgrade_progress.setValue(100)
            self.upgrade_percent_label.setText('%100')
        self.upgrade_progress_caption.setText(
            'Tamamlandı' if not failed and not aborted else
            'Durduruldu' if aborted else 'Bazı paketler başarısız')
        self.upgrade_label.setText(operation_result(ok,failed,aborted,self.language))
        self.upgrade_log.append('\n'+translate('SONUÇ: ',self.language)+operation_result(ok,failed,aborted,self.language))
        self.upgrade_activity.append('SONUÇ: '+operation_result(ok,failed,aborted,self.language))
        if not failed and not aborted:
            self.upgrade_activity.hide()
            self.upgrade_activity_header.hide()
            self.upgrade_activity_toggle_btn.setText('İşlem günlüğünü göster')
            self.upgrade_log.hide()
            self.upgrade_toggle_btn.setText('Teknik bilgiler')
        self.operation_finish(self._upgrade_operation_id,ok,failed,aborted)
        self.upgrade_stage_label.setText(translate('Durduruldu' if aborted else ('Tamamlandı' if not failed else 'Bazı paketler başarısız'),self.language))
        USER_DIR.mkdir(parents=True,exist_ok=True)
        with (USER_DIR/'install-history.jsonl').open('a',encoding='utf-8') as fh:
            fh.write(json.dumps({'date':datetime.now().astimezone().isoformat(),'type':'upgrade','success':ok,'failure':failed,'cancelled':aborted,'packages':self.upgrade_worker.ids,'failed_packages':getattr(self,'last_failed_upgrades',[])},ensure_ascii=False)+'\n')
        self.set_upgrade_busy(False)
        self.retry_failed_btn.setEnabled(False)
        self.refresh_dashboard()
        self.upgrade_status.setText(translate('Güncelleme tamamlandı; işlem sonlanınca liste yeniden taranacak…',self.language))

    def placeholder_table(self,cols):
        w=QTableWidget(0,len(cols));w.setHorizontalHeaderLabels(cols);w.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch);w.setMinimumHeight(310);return w
    def profiles(self,l):
        self.title(l,'Kurulum Profilleri','Programları ve klasör tercihlerini kaydet; yeni Windows kurulumunda yeniden kullan.')
        row=hbox()
        for txt,callback,primary in [
            ('＋ Yeni profil',self.new_profile,True),('Düzenle',self.edit_profile,False),
            ('Klasör ekle',self.add_profile_folder,False),('Sil',self.delete_profile,False),
            ('Yüklüleri tara',self.scan_installed,False),('İçe aktar',self.import_profile,False),
            ('Dışa aktar',self.export_profile,False),('Kurulum listesine aktar',self.apply_profile,False)]:
            row.addWidget(button(txt,callback,primary))
        l.addLayout(row)
        self.profile_table=self.placeholder_table(['Profil','Paket','Klasör','Dosya'])
        self.profile_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.profile_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.profile_table.itemSelectionChanged.connect(self.update_profile_note)
        self.profile_table.setMinimumHeight(240)
        l.addWidget(self.profile_table)
        self.profile_note=label('Kayıtlı profiller listeleniyor…',11,muted=True);l.addWidget(self.profile_note)
        l.addWidget(label('Profil yalnızca paket kimlikleri ve klasör YOLLARINI içerir; dosyalar, şifreler ve oturumlar kaydedilmez. Kurulum ancak ayrıca onaylanır.',10,muted=True))
        self.reload_profiles()

    def reload_profiles(self, selected_path=None):
        self.profile_records=list_profiles()
        table=self.profile_table
        table.blockSignals(True);table.setRowCount(len(self.profile_records))
        selection=0
        for i,(path,info) in enumerate(self.profile_records):
            for j,value in enumerate([info['name'],str(len(info['packages'])),str(len(info['folders'])),path.name]):
                table.setItem(i,j,QTableWidgetItem(value))
            if selected_path is not None and path==selected_path:selection=i
        if self.profile_records:table.selectRow(selection)
        table.blockSignals(False)
        self.update_profile_note()

    def chosen_profile(self):
        row=self.profile_table.currentRow()
        if row<0 or row>=len(self.profile_records):
            QMessageBox.information(self,'Profil seçimi','Önce listeden bir profil seç.')
            return None
        return self.profile_records[row]

    def update_profile_note(self):
        row=self.profile_table.currentRow()
        if 0<=row<len(self.profile_records):
            path,info=self.profile_records[row]
            self.profile_note.setText(f"{info['name']} • {len(info['packages'])} program • {len(info['folders'])} klasör tercihi")
        else:self.profile_note.setText('Henüz kayıtlı profil yok. Yeni profil oluşturabilirsin.')

    def new_profile(self):
        name,ok=QInputDialog.getText(self,translate('Yeni profil',self.language),translate('Profil adı:',self.language))
        if not ok or not name.strip():return
        try:
            path=USER_DIR/'profiles'/('profile-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json')
            ids=sorted(self.selected | getattr(self,'extra_packages',set()))
            write_profile(path,{'name':name.strip()[:100],'packages':ids,'folders':[]})
            save_event('profile','Oluşturuldu',str(path));self.reload_profiles(path)
        except (OSError,ValueError) as exc:QMessageBox.warning(self,'Profil',str(exc))

    def edit_profile(self):
        chosen=self.chosen_profile()
        if not chosen:return
        path,info=chosen
        name,ok=QInputDialog.getText(self,translate('Profil adını değiştir',self.language),translate('Profil adı:',self.language),text=info['name'])
        if not ok:return
        if not name.strip():QMessageBox.warning(self,'Profil','Profil adı boş olamaz.');return
        package_text,ok=QInputDialog.getMultiLineText(self,'Paketleri düzenle','Paket kimlikleri (her satıra bir tane):', '\n'.join(info['packages']))
        if not ok:return
        packages=[x.strip() for x in package_text.splitlines() if x.strip()]
        try:
            write_profile(path,{'name':name.strip(),'packages':packages,'folders':info['folders']})
            save_event('profile','Düzenlendi',str(path));self.reload_profiles(path)
        except (OSError,ValueError) as exc:QMessageBox.warning(self,'Profil',str(exc))

    def add_profile_folder(self):
        chosen=self.chosen_profile()
        if not chosen:return
        path,info=chosen
        folder=QFileDialog.getExistingDirectory(self,'Profilde saklanacak klasörü seç',str(Path.home()))
        if not folder:return
        try:
            write_profile(path,{**info,'folders':info['folders']+[folder]})
            save_event('profile','Klasör tercihi eklendi',str(path));self.reload_profiles(path)
        except (OSError,ValueError) as exc:QMessageBox.warning(self,'Profil',str(exc))

    def delete_profile(self):
        chosen=self.chosen_profile()
        if not chosen:return
        path,info=chosen
        if QMessageBox.question(self,'Profil silinsin mi?',f"'{info['name']}' profili silinsin mi?\nBilgisayarındaki programlar ve dosyalar silinmeyecek.",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        try:
            path.unlink();save_event('profile','Silindi',str(path));self.reload_profiles()
        except OSError as exc:QMessageBox.warning(self,'Profil',str(exc))

    def apply_profile(self):
        chosen=self.chosen_profile()
        if not chosen:return
        _,info=chosen
        known={p[2] for p in CATALOG}
        self.selected=set(info['packages']) & known
        self.extra_packages=set(info['packages'])-known
        self.switch(1);self.refresh_catalog()
        QMessageBox.information(self,'Kurulum listesi',f"{len(info['packages'])} paket kurulum seçimine aktarıldı. Hiçbir program kurulmadı; kurulum için Program Kurucu'da ayrıca onay vermelisin.")

    def scan_installed(self):
        if sys.platform != 'win32':
            QMessageBox.information(self, 'Tarama', 'Yüklü programlar yalnızca Windows üzerinde taranabilir.')
            return
        if getattr(self, 'inventory_worker', None) and self.inventory_worker.isRunning():
            return
        self.profile_note.setText('Yüklü programlar arka planda taranıyor…')
        self.inventory_worker =self.retain_worker(InventoryWorker())
        self.inventory_worker.completed.connect(self.inventory_complete)
        self.inventory_worker.start()

    def inventory_complete(self, ids, error):
        if error:
            self.profile_note.setText('Tarama başarısız: ' + error[:180])
            QMessageBox.warning(self, 'Winget taraması', error)
            return
        self.detected_ids = ids
        known = {p[2] for p in CATALOG}
        self.selected = set(ids) & known
        self.extra_packages = set(ids) - known
        self.profile_note.setText(f'{len(ids)} program bulundu; {len(self.extra_packages)} tanesi katalog dışında.')
        QMessageBox.information(self, 'Envanter', f'Winget tarafından {len(ids)} paket tanındı. Tam liste profil olarak dışa aktarılabilir.')
        self.refresh_catalog()

    def export_profile(self):
        chosen=self.chosen_profile()
        if not chosen:return
        _,info=chosen
        dest,_=QFileDialog.getSaveFileName(self,'Profil dışa aktar',str(Path.home()/'RunDows-profil.json'),'JSON (*.json)')
        if not dest:return
        try:
            target=Path(dest)
            if target.exists() and QMessageBox.question(self,'Dosya mevcut','Dosyanın üzerine yazılsın mı?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
            write_profile(target,info)
            save_event('profile','Dışa aktarıldı',str(target))
            QMessageBox.information(self,'Profil',f"{len(info['packages'])} paket içeren profil dışa aktarıldı.")
        except (OSError,ValueError) as exc:QMessageBox.warning(self,'Profil',str(exc))

    def import_profile(self):
        path,_=QFileDialog.getOpenFileName(self,'Profil seç',str(Path.home()),'JSON (*.json)')
        if not path:return
        try:
            data=read_profile(Path(path))
            target=USER_DIR/'profiles'/('import-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json')
            write_profile(target,data)
            save_event('profile','İçe aktarıldı',path);self.reload_profiles(target)
            QMessageBox.information(self,'Profil',f"'{data['name']}' içe aktarıldı. Kurulum yapılmadı. 'Kurulum listesine aktar' ile hazırlayabilirsin.")
        except (OSError,ValueError,TypeError) as exc:QMessageBox.warning(self,'Geçersiz profil',str(exc))
    def files(self,l):
        self.title(l,'Dosya ve Ayarlar','Yedek arşivlerini görüntüle, doğrula ve güvenli biçimde geri yükle.')
        row=hbox()
        row.addWidget(button('Klasör yedeği oluştur',self.backup_files,True))
        row.addWidget(button('Yedekleri listele',self.list_backup_files))
        row.addWidget(button('Yedeği incele',self.preview_backup))
        row.addWidget(button('Yedekten geri yükle',self.restore_files))
        row.addStretch();l.addLayout(row)
        l.addWidget(label('Arşivdeki tüm yollar önceden denetlenir. Mevcut dosyaların üzerine yazılmaz. Yalnızca seçtiğin kaynak ve hedefler kullanılır.',10,muted=True))

    def list_backup_files(self):
        folder=QFileDialog.getExistingDirectory(self,'Yedek arşivlerinin bulunduğu klasör',str(Path.home()))
        if not folder:return
        items=list_backups(folder)
        if not items:
            QMessageBox.information(self,'Yedekler','Bu klasörde ZIP yedeği bulunamadı.');return
        dialog=QDialog(self);dialog.setWindowTitle('Bulunan ZIP yedekleri');dialog.resize(720,420)
        layout=QVBoxLayout(dialog)
        table=QTableWidget(len(items),3)
        table.setHorizontalHeaderLabels(['Dosya','Boyut','Konum'])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for i,item in enumerate(items):
            for j,value in enumerate((item.name, f'{item.stat().st_size/1024/1024:.2f} MB', str(item.parent))):
                cell=QTableWidgetItem(value);cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable);table.setItem(i,j,cell)
        layout.addWidget(table)
        def inspect_selected():
            index=table.currentRow()
            if index<0:QMessageBox.information(dialog,'Seçim','Önce bir yedek seç.');return
            dialog.accept();self.show_backup_preview(items[index])
        layout.addWidget(button('Seçili yedeği incele',inspect_selected,True))
        dialog.exec()

    def show_backup_preview(self,archive):
        try:data=inspect_backup(Path(archive))
        except (OSError,ValueError,zipfile.BadZipFile) as exc:
            QMessageBox.warning(self,'Geçersiz yedek',str(exc));return
        dialog=QDialog(self);dialog.setWindowTitle('Yedek Önizleme — '+Path(archive).name);dialog.resize(760,520)
        layout=QVBoxLayout(dialog)
        layout.addWidget(label(f"{data['count']} dosya · {data['bytes']/1024/1024:.2f} MB · SHA-256: {data['sha256']}",10))
        table=QTableWidget(len(data['files']),2)
        table.setHorizontalHeaderLabels(['Arşiv içindeki yol','Boyut (KB)'])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for i,item in enumerate(data['files']):
            for j,value in enumerate((item['path'],f"{item['size']/1024:.1f}")):
                cell=QTableWidgetItem(value);cell.setFlags(cell.flags() & ~Qt.ItemFlag.ItemIsEditable);table.setItem(i,j,cell)
        layout.addWidget(table)
        layout.addWidget(button('Kapat',dialog.accept))
        dialog.exec()

    def preview_backup(self):
        source,_=QFileDialog.getOpenFileName(self,'İncelenecek ZIP yedeği',str(Path.home()),'ZIP (*.zip)')
        if source:self.show_backup_preview(Path(source))

    def start_task(self, heading, operation, args, event_type, event_text, success_text, result_callback=None):
        if getattr(self, '_active_task', None) and self._active_task.isRunning():
            QMessageBox.information(self, 'RunDows', 'Başka bir sistem işlemi devam ediyor.')
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(heading)
        dialog.setMinimumWidth(410)
        layout = QVBoxLayout(dialog)
        message = label('İşlem devam ediyor. Büyük dosyalarda biraz sürebilir.', 11)
        layout.addWidget(message)
        indicator = QProgressBar()
        indicator.setRange(0, 0)  # Indeterminate: underlying tools do not supply progress.
        layout.addWidget(indicator)
        dialog.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
        self._active_task =self.retain_worker(TaskWorker(operation, *args))
        self._task_dialog = dialog
        worker = self._active_task
        def completed(result):
            indicator.setRange(0, 1); indicator.setValue(1)
            save_event(event_type, event_text, f'{args[-1] if args else heading} • {str(result)[:160]}'[:400])
            dialog.accept()
            if result_callback: result_callback(result)
            else: QMessageBox.information(self, heading, success_text(result))
        def failed(message):
            dialog.reject()
            save_event(event_type, 'Başarısız', message[:300])
            QMessageBox.warning(self, heading + ' başarısız', message)
        worker.succeeded.connect(completed)
        worker.failed.connect(failed)
        def finished():
            if self._active_task is worker:
                self._active_task=None
                self._task_dialog=None
            worker.deleteLater()
        worker.finished.connect(finished)
        worker.start()
        dialog.open()  # Non-blocking dialog keeps event loop responsive.

    def backup_files(self):
        source=QFileDialog.getExistingDirectory(self,'Yedeklenecek klasör',str(Path.home()))
        if not source:return
        target,_=QFileDialog.getSaveFileName(self,'Yedeği kaydet',str(Path.home()/'RunDows-yedek.zip'),'ZIP (*.zip)')
        if not target:return
        if QMessageBox.question(self,'Yedeklemeyi onayla',f'{source}\n\nHedef: {target}\n\nDosya içerikleri ZIP arşivine kopyalanacak. Devam edilsin mi?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.start_task('Klasör yedeği',safe_backup,(Path(source),Path(target)),'backup','Başarılı',lambda count:f'{count} dosya ZIP arşivine kaydedildi.')
    def restore_files(self):
        source,_=QFileDialog.getOpenFileName(self,'RunDows ZIP yedeği seç',str(Path.home()),'ZIP (*.zip)')
        if not source:return
        dest=QFileDialog.getExistingDirectory(self,'Geri yükleme hedefi (yeni/boş klasör önerilir)',str(Path.home()))
        if not dest:return
        try:details=inspect_backup(Path(source),Path(dest))
        except (OSError,ValueError,zipfile.BadZipFile) as exc:
            QMessageBox.warning(self,'Yedek doğrulanamadı',str(exc));return
        question=f"{details['count']} dosya ({details['bytes']/1024/1024:.2f} MB)\nKaynak: {source}\nHedef: {dest}\n\nMevcut dosyaların üzerine yazılmayacak. Devam edilsin mi?"
        if QMessageBox.question(self,'Geri yüklemeyi onayla',question,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.start_task('Dosya geri yükleme',restore_backup,(Path(source),Path(dest)),'restore','Başarılı',lambda count:f'{count} dosya geri yüklendi.')
    def drivers(self,l):
        self.title(l,'Sürücü Merkezi',translate('Donanımı, yüklü sürücü paketlerini ve yedeklerini aynı sayfada incele.',self.language))
        row=hbox();self.devices_scan_btn=button('Donanımı tara / yenile',self.scan_devices,True);row.addWidget(self.devices_scan_btn)
        row.addWidget(button('Tüm sürücüleri kontrol et',self.scan_all_driver_updates,True))
        row.addWidget(button('Sürücü paketlerini listele',self.inspect_drivers));row.addWidget(button('Windows Update',self.open_windows_update));row.addWidget(button('Microsoft Update Catalog',self.open_driver_catalog));row.addWidget(button('Sürücüleri yedekle',self.backup_drivers));row.addWidget(button('Yedekleri incele / geri yükle',self.review_driver_backup));row.addStretch();l.addLayout(row)
        self.driver_sections=QStackedWidget()
        l.addWidget(self.driver_sections)
        device_page=QWidget();device_layout=vbox(8);device_page.setLayout(device_layout)
        package_page=QWidget();package_layout=vbox(8);package_page.setLayout(package_layout)
        backup_page=QWidget();backup_layout=vbox(8);backup_page.setLayout(backup_layout)
        all_page=QWidget();all_layout=vbox(8);all_page.setLayout(all_layout)
        self.driver_sections.addWidget(device_page)
        self.driver_sections.addWidget(package_page)
        self.driver_sections.addWidget(backup_page)
        self.driver_sections.addWidget(all_page)
        all_layout.addWidget(label('Toplu Sürücü Güncelleme Denetimi',17,True))
        self.all_driver_status=label('Tüm aygıtları kontrol etmek için üstteki tarama düğmesini kullan.',11,muted=True)
        self.all_driver_status.setWordWrap(True);all_layout.addWidget(self.all_driver_status)
        self.all_driver_sources=label('Kaynaklar: henüz sorgulanmadı.',10,muted=True)
        self.all_driver_sources.setWordWrap(True)
        all_layout.addWidget(self.all_driver_sources)
        self.all_driver_table=QTableWidget(0,6)
        self.all_driver_table.setHorizontalHeaderLabels(['Seç','Aygıt','Mevcut sürüm','Windows Update adayı','Durum','Üretici kaynağı'])
        self.all_driver_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.all_driver_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.all_driver_table.verticalHeader().hide()
        self.all_driver_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.all_driver_table.horizontalHeader().setSectionResizeMode(4,QHeaderView.ResizeMode.Stretch)
        self.all_driver_table.setColumnWidth(0,55)
        self.all_driver_table.setMinimumHeight(300)
        all_layout.addWidget(self.all_driver_table)
        row_all=hbox()
        row_all.addWidget(button('Uygun adayları seç',self.select_all_driver_updates))
        row_all.addWidget(button('Seçili aygıtın üretici sayfası',self.open_bulk_driver_source))
        row_all.addWidget(button('Seçilenleri indir ve kur',self.install_all_driver_updates,True))
        row_all.addWidget(button('Günlüğü kopyala',self.copy_all_driver_log))
        row_all.addStretch();all_layout.addLayout(row_all)
        self.all_driver_progress=QProgressBar();self.all_driver_progress.setRange(0,100)
        self.all_driver_progress.setTextVisible(False)
        all_layout.addWidget(self.all_driver_progress)
        self.all_driver_log=QTextEdit();self.all_driver_log.setReadOnly(True)
        self.all_driver_log.setFixedHeight(105);all_layout.addWidget(self.all_driver_log)
        all_layout.addWidget(label('Not: Windows Update adayı bulunmayan bir sürücü güncel kabul edilmez. Üreticinin resmî destek kaynağını ayrıca kontrol edin.',10,muted=True))
        self._all_driver_rows=[]
        all_layout.addWidget(label('Üretici raporundaki sürücü önerileri',13,True))
        self.all_oem_table=QTableWidget(0,4)
        self.all_oem_table.setHorizontalHeaderLabels(['Önerilen paket','Sürüm','Aygıt eşleşmesi','İşlem'])
        self.all_oem_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.all_oem_table.verticalHeader().hide()
        self.all_oem_table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.all_oem_table.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeMode.Stretch)
        self.all_oem_table.setMaximumHeight(175)
        all_layout.addWidget(self.all_oem_table)
        self.all_oem_caption=label('OEM önerileri ancak üretici raporu doğrulanırsa görünür; burada otomatik kurulum yapılmaz.',10,muted=True)
        self.all_oem_caption.setWordWrap(True)
        all_layout.addWidget(self.all_oem_caption)
        device_layout.addWidget(label('Donanım ve Aygıtlar',17,True))
        sources_note=label('Güncelleme kaynakları: Windows Update, Microsoft Update Catalog ve doğrulanmış üretici desteği. Tarama yalnızca yüklü sürücüleri ve aygıt durumlarını gösterir; otomatik güncelleme bulunduğu anlamına gelmez.',10,muted=True)
        sources_note.setWordWrap(True)
        device_layout.addWidget(sources_note)
        filters=hbox();self.device_search=QLineEdit();self.device_search.setPlaceholderText('Aygıt adı, üretici veya donanım kimliği ara...');self.device_search.textChanged.connect(self.render_devices);filters.addWidget(self.device_search,1)
        self.device_problem_filter=QCheckBox('Yalnızca sorunlu aygıtlar');self.device_problem_filter.toggled.connect(self.render_devices);filters.addWidget(self.device_problem_filter);device_layout.addLayout(filters)
        self.device_summary=label('Henüz tarama yapılmadı. “Donanımı tara / yenile” düğmesini kullan.',11,muted=True);device_layout.addWidget(self.device_summary)
        self.device_table=QTableWidget(0,5);self.device_table.setHorizontalHeaderLabels(['Aygıt','Aygıt türü','Üretici','Durum','Windows sınıfı'])
        self.device_table.verticalHeader().hide();self.device_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.device_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.device_table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.device_table.setColumnWidth(1,175);self.device_table.setColumnWidth(2,155);self.device_table.setColumnWidth(3,100);self.device_table.setColumnWidth(4,110)
        self.device_table.setMinimumHeight(280);self.device_table.itemSelectionChanged.connect(self.show_device_details);device_layout.addWidget(self.device_table)
        self.device_details=QTextEdit();self.device_details.setReadOnly(True);self.device_details.setPlaceholderText(translate('Aygıt seçildiğinde bilgileri burada gösterilir.',self.language));self.device_details.setMaximumHeight(135);device_layout.addWidget(self.device_details)
        acts=hbox()
        acts.addWidget(button('Seçili aygıtı Catalog’da ara',self.open_selected_device_catalog))
        acts.addWidget(button('Üretici desteği',self.open_selected_device_support))
        acts.addWidget(button('Windows Update adaylarını ara',self.search_selected_driver_updates))
        acts.addWidget(button('Windows Update ile yükle',self.install_selected_windows_driver))
        acts.addWidget(button('Doğrulanmış INF seç ve güncelle',self.begin_verified_driver_update,True))
        acts.addStretch();device_layout.addLayout(acts)
        self.driver_update_note=label('Akış: Aygıtı seç → Resmî kaynağı aç → INF paketini seç → Kimlik ve CAT imzasını doğrula → Yedekle → Onaylı kurulum.',10,muted=True)
        self.driver_update_note.setWordWrap(True)
        device_layout.addWidget(self.driver_update_note)
        self._driver_update_candidates=[]
        self._driver_update_device_id=None
        self.device_records=[];self.visible_device_records=[];self.devices_worker=None

        package_layout.addWidget(label('Sürücü Paketleri',17,True))
        self.driver_packages_summary=label('Paketleri görüntülemek için “Sürücü paketlerini listele” düğmesini kullan.',11,muted=True);package_layout.addWidget(self.driver_packages_summary)
        self.driver_packages_table=QTableWidget(0,6)
        self.driver_packages_table.setHorizontalHeaderLabels(['Yayımlanan INF','Özgün INF','Sağlayıcı','Sınıf','Tarih','Sürüm'])
        self.driver_packages_table.verticalHeader().hide()
        self.driver_packages_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.driver_packages_table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.driver_packages_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeMode.Stretch)
        self.driver_packages_table.setMinimumHeight(210);package_layout.addWidget(self.driver_packages_table)
        self.driver_packages_output=QTextEdit();self.driver_packages_output.setReadOnly(True)
        self.driver_packages_output.setPlaceholderText('Sürücü paketlerinin ham çıktısı burada gösterilir.')
        self.driver_packages_output.setMaximumHeight(120);package_layout.addWidget(self.driver_packages_output)
        backup_layout.addWidget(label('Yerel Sürücü Yedeği • INF İnceleme',17,True))
        self.driver_backup_summary=label('“Yedekleri incele / geri yükle” ile bir klasör seç.',11,muted=True);backup_layout.addWidget(self.driver_backup_summary)
        self.driver_backup_table=QTableWidget(0,3);self.driver_backup_table.setHorizontalHeaderLabels(['INF dosyası','Boyut','Donanım kimlikleri'])
        self.driver_backup_table.verticalHeader().hide()
        self.driver_backup_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.driver_backup_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.driver_backup_table.horizontalHeader().setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        self.driver_backup_table.setMinimumHeight(170);backup_layout.addWidget(self.driver_backup_table)
        self.driver_backup_info=QTextEdit();self.driver_backup_info.setReadOnly(True);self.driver_backup_info.setMaximumHeight(110);backup_layout.addWidget(self.driver_backup_info)
        self.driver_backup_table.itemSelectionChanged.connect(self.update_driver_backup_info)
        backup_actions=hbox();backup_actions.addWidget(button('Seçili INF uyumluluğunu denetle / yükle',self.restore_selected_driver_backup,True));backup_actions.addStretch();backup_layout.addLayout(backup_actions)
        self.driver_backup_records=[];self.driver_backup_root=None
        self.driver_sections.setCurrentIndex(0)

    def show_driver_section(self,index):
        self.driver_sections.setCurrentIndex(index)

    def focus_device_details(self):
        self.show_driver_section(0)
        self.device_search.setFocus()
        self.device_summary.setText('Aygıt listesinde bir satır seç; ayrıntılar hemen altında gösterilir.')

    def run_driver_inline(self, heading, operation, args, on_success, on_failure=None):
        if getattr(self,'_driver_inline_busy',False):
            self.driver_packages_summary.setText(translate('Bir sürücü işlemi hâlâ devam ediyor.',self.language));return
        self._driver_inline_busy=True
        operation_id=self.operation_begin('driver',heading)
        self.driver_packages_summary.setText(translate(heading,self.language)+translate(' devam ediyor…',self.language))
        worker=TaskWorker(operation,*args)
        self._driver_inline_task=self.retain_worker(worker)
        outcome={'succeeded':False,'result':None}
        def completed(result):
            outcome['succeeded']=True
            outcome['result']=result
            self.operation_finish(operation_id,1)
            save_event('drivers','Tamamlandı',heading)
            self.driver_packages_summary.setText(translate(heading,self.language)+translate(' tamamlandı.',self.language))
        def failed(message):
            self.operation_center.log(operation_id,message)
            self.operation_finish(operation_id,0,1)
            self.driver_packages_summary.setText(translate(heading,self.language)+translate(' başarısız: ',self.language)+safe_failure_detail(message,240))
            if on_failure is not None:
                on_failure(message)
        def finished():
            self._driver_inline_busy=False
            self._driver_inline_task=None
            worker.deleteLater()
            if outcome['succeeded']:
                on_success(outcome['result'])
        worker.succeeded.connect(completed);worker.failed.connect(failed);worker.finished.connect(finished)
        self.queue_operation_worker(operation_id,worker)

    def scan_devices(self):
        self.show_driver_section(0)
        if getattr(self,'_devices_scan_busy',False):
            self.device_summary.setText(translate('Donanım taraması devam ediyor…',self.language));return
        self._devices_scan_busy=True
        self.devices_scan_btn.setEnabled(False)
        self.device_summary.setText(translate('Windows aygıtları arka planda yeniden taranıyor…',self.language))
        worker=TaskWorker(device_inventory)
        self.devices_worker=self.retain_worker(worker)
        def completed(items):
            self.device_records=items
            self._devices_scanned_once=True
            self.render_devices()
            self.refresh_dashboard()
            save_event('devices','Tarandı',f'{len(items)} aygıt incelendi.')
        def failed(message):
            self.device_summary.setText(translate('Aygıt taraması başarısız: ',self.language)+safe_failure_detail(message,250))
            QMessageBox.warning(self,'Donanım taraması başarısız',message)
        def finished():
            self._devices_scan_busy=False
            self.devices_worker=None
            self.devices_scan_btn.setEnabled(True)
            worker.deleteLater()
        worker.succeeded.connect(completed);worker.failed.connect(failed);worker.finished.connect(finished)
        worker.start()

    def render_devices(self,*_):
        query=self.device_search.text().casefold().strip()
        only=self.device_problem_filter.isChecked()
        self.visible_device_records=sorted(
            (d for d in self.device_records
             if (not only or d.get('problem'))
             and (not query or query in ' '.join(str(v) for v in d.values()).casefold())),
            key=lambda d:(not bool(d.get('problem')),str(d.get('name','')).casefold()))
        from rundows.services import display_device_name
        table=self.device_table;table.setRowCount(len(self.visible_device_records))
        for i,d in enumerate(self.visible_device_records):
            problematic=bool(d.get('problem'))
            status='Sorunlu' if problematic else d.get('status','Bilinmiyor')
            values=(display_device_name(d),translate(device_type_label(d),self.language),d.get('manufacturer','—'),translate(status,self.language),d.get('class_name','—'))
            for j,value in enumerate(values):
                cell=QTableWidgetItem(str(value))
                if problematic and j==3:
                    cell.setToolTip(translate('Windows bu aygıt için bir sorun bildirdi. Ayrıntıları görmek için satırı seçin.',self.language))
                table.setItem(i,j,cell)
        errors=sum(bool(d.get('problem')) for d in self.device_records)
        self.device_summary.setText(translate(
            f'{len(self.visible_device_records)} aygıt gösteriliyor · '
            f'{errors} sorunlu · Toplam {len(self.device_records)}'
            + (' · Sorunlu aygıtlar listenin başında' if errors else ''),self.language))
        self.device_details.clear()

    def selected_device(self):
        row=self.device_table.currentRow()
        if 0<=row<len(self.visible_device_records):return self.visible_device_records[row]
        QMessageBox.information(self,'Aygıt seç','Önce listeden bir aygıt seçin.');return None

    def show_device_details(self):
        row=self.device_table.currentRow()
        if not 0<=row<len(self.visible_device_records):return
        d=self.visible_device_records[row]
        self.device_details.setPlainText(format_device_details(d,self.language))

    def scan_all_driver_updates(self):
        """Inventory every connected device, and query WUA only once."""
        self.show_driver_section(3)
        if sys.platform!='win32':
            self.all_driver_status.setText('Bu tarama yalnızca Windows üzerinde desteklenir.')
            return
        if any(getattr(self,key,False) for key in
               ('_all_driver_scan_busy','_all_driver_install_busy','_driver_inline_busy',
                '_driver_update_busy','_driver_discovery_busy')):
            self.all_driver_status.setText('Önce devam eden sürücü işleminin tamamlanmasını bekleyin.')
            return
        self._all_driver_scan_busy=True
        self._all_driver_rows=[]
        self.all_driver_table.setRowCount(0)
        self.all_oem_table.setRowCount(0)
        self.all_oem_caption.setText('Üretici raporu araştırılıyor; kurulum yapılmaz.')
        self.all_driver_progress.setValue(0)
        self.all_driver_log.clear()
        self.all_driver_status.setText('Bağlı aygıtlar ve Windows Update adayları taranıyor…')
        self.all_driver_sources.setText('Windows Update sorgulanıyor; üretici aracı uygunluk kontrolü sırada.')
        worker=TaskWorker(windows_update_all_driver_candidates)
        self._all_driver_scan_worker=self.retain_worker(worker)
        def completed(result):
            self._all_driver_rows=list(result['rows'])
            table=self.all_driver_table
            table.setRowCount(len(self._all_driver_rows))
            from rundows.services import display_device_name
            for index,entry in enumerate(self._all_driver_rows):
                device=entry['device']
                candidate=entry['candidate']
                checkbox=QTableWidgetItem('')
                checkbox.setFlags(Qt.ItemFlag.ItemIsEnabled|Qt.ItemFlag.ItemIsUserCheckable)
                checkbox.setCheckState(Qt.CheckState.Unchecked)
                if not candidate or not candidate.get('update_id'):
                    checkbox.setFlags(Qt.ItemFlag.ItemIsEnabled)
                table.setItem(index,0,checkbox)
                source=official_source_for_device(device)
                entry['official_source']=source
                values=(display_device_name(device),
                        str(device.get('driver_version') or device.get('version') or 'Bilinmiyor'),
                        str(candidate.get('version') or '—') if candidate else '—',
                        entry['status'],source['name'])
                for column,value in enumerate(values,1):
                    cell=QTableWidgetItem(str(value))
                    cell.setToolTip(str(candidate.get('title') or '') if candidate else entry['status'])
                    table.setItem(index,column,cell)
            count=sum(bool(x['candidate'] and x['candidate'].get('update_id'))
                      for x in self._all_driver_rows)
            self.all_driver_status.setText(
                f'{result["devices"]} aygıt kontrol edildi · {count} kimliği doğrulanabilir '
                'Windows Update adayı · Kalan aygıtlar için resmî üretici kontrolü gerekebilir.')
            self.all_driver_log.append(self.all_driver_status.text())
            oem=result.get('oem') or {}
            self.all_driver_sources.setText(
                'Windows Update: sorgulandı · Üretici: '+str(oem.get('summary') or 'Taranamadı')+
                ' · Diğer üretici kaynakları: otomatik tarama desteği henüz yok')
            if oem:
                self.all_driver_log.append('Üretici taraması: '+str(oem.get('summary') or 'Sonuç yok'))
                suggestions=oem.get('recommendations') or []
                self.all_driver_log.append(
                    f'Üretici raporu: {len(suggestions)} okunabilir sürücü önerisi.'
                    if suggestions else 'Üretici raporunda ayrıştırılabilir sürücü önerisi yok.')
                for suggested in suggestions[:25]:
                    self.all_driver_log.append(
                        'OEM önerisi: '+suggested['title']+' · '+suggested['version']+
                        ' · Windows Update üzerinden otomatik kurulamaz.')
            oem_diagnostics=result.get('oem_matches') or {}
            verified=oem_diagnostics.get('matched') or []
            unpaired=oem_diagnostics.get('unmatched') or []
            entries=[(entry['recommendation'],
                      str(entry['device'].get('name') or entry['device'].get('instance_id') or 'Aygıt'),
                      entry['status']) for entry in verified]
            entries.extend((entry,'Eşleşen aygıt doğrulanamadı','Yalnızca üretici önerisi')
                           for entry in unpaired)
            table=self.all_oem_table
            table.setRowCount(len(entries))
            for index,(recommendation,device_name,status) in enumerate(entries):
                values=(recommendation.get('title') or 'Bilinmiyor',
                        recommendation.get('version') or 'Bilinmiyor',
                        device_name,'Üretici aracında incele')
                for column,value in enumerate(values):
                    item=QTableWidgetItem(str(value))
                    item.setToolTip(status+' · RunDows bu öneriyi otomatik kurmaz.')
                    table.setItem(index,column,item)
            self.all_oem_caption.setText(
                f'{len(verified)} kimliği eşleşen OEM önerisi · {len(unpaired)} eşleşmeyen öneri. '
                'Hiçbiri Windows Update kurulum kuyruğuna otomatik eklenmez.')
            for name, coverage in (result.get('sources') or {}).items():
                self.all_driver_log.append(name+': '+coverage)
        def failed(message):
            self.all_driver_status.setText('Toplu sürücü taraması başarısız: '+
                                           safe_failure_detail(message,240))
            self.all_driver_log.append(self.all_driver_status.text())
        def finished():
            self._all_driver_scan_busy=False
            self._all_driver_scan_worker=None
            worker.deleteLater()
        worker.succeeded.connect(completed)
        worker.failed.connect(failed)
        worker.finished.connect(finished)
        worker.start()

    def open_bulk_driver_source(self):
        row=self.all_driver_table.currentRow()
        if not 0<=row<len(getattr(self,'_all_driver_rows',[])):
            self.all_driver_status.setText('Önce listeden aygıtı seçin.')
            return
        device=self._all_driver_rows[row]['device']
        source=official_source_for_device(device)
        url=source['url'] or catalog_search_url(device)
        if url:
            QDesktopServices.openUrl(QUrl(url))
            self.all_driver_log.append('Resmî kaynak açıldı: '+source['name']+
                                       ' · Güncelleme bulunduğu doğrulanmadı.')
        else:
            self.all_driver_status.setText('Aygıtın resmî kaynağı otomatik belirlenemedi.')

    def select_all_driver_updates(self):
        """Selection is explicit; no automatic installation from scan results."""
        for row,record in enumerate(getattr(self,'_all_driver_rows',[])):
            candidate=record['candidate']
            item=self.all_driver_table.item(row,0)
            if item and candidate and candidate.get('update_id'):
                item.setCheckState(Qt.CheckState.Checked)

    def copy_all_driver_log(self):
        value=self.all_driver_log.toPlainText()
        if value.strip():
            QApplication.clipboard().setText(value)

    def install_all_driver_updates(self):
        self.show_driver_section(3)
        if sys.platform!='win32':return
        if any(getattr(self,key,False) for key in
               ('_all_driver_scan_busy','_all_driver_install_busy','_driver_inline_busy',
                '_driver_update_busy','_driver_discovery_busy')):
            self.all_driver_status.setText('Önce devam eden sürücü işlemini tamamlayın.')
            return
        selections=[]
        for index,entry in enumerate(getattr(self,'_all_driver_rows',[])):
            item=self.all_driver_table.item(index,0)
            if item and item.checkState()==Qt.CheckState.Checked and entry['candidate']:
                selections.append((dict(entry['device']),dict(entry['candidate'])))
        if not selections:
            self.all_driver_status.setText('Önce kurulacak Windows Update sürücü adaylarını seçin.')
            return
        try:
            for device,candidate in selections:
                check_update_request(device,candidate)
            device_ids=[str(device['instance_id']).casefold() for device,_ in selections]
            if len(device_ids)!=len(set(device_ids)):
                raise ValueError('Aynı aygıt için birden fazla aday seçildi; önce birini seçin.')
        except (KeyError,ValueError) as exc:
            self.all_driver_status.setText('Seçim reddedildi: '+safe_failure_detail(exc,240))
            return
        target=USER_DIR/'driver-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        details='\n'.join(
            '• '+str(device.get('name') or device['instance_id'])+
            ' → '+str(candidate.get('title') or '')+' · '+str(candidate.get('version') or '')
            for device,candidate in selections)
        if QMessageBox.question(
            self,'Toplu sürücü indirme ve kurulum onayı',
            f'{len(selections)} sürücü için Windows Update üzerinden indirme ve kurulum yapılacak:\n\n'
            +details[:5500]+
            '\n\nÖNCE mevcut üçüncü taraf sürücülerin tek yedeği alınacak:'
            '\n'+str(target)+
            '\nYedek doğrulanamazsa hiçbir sürücü indirilmeyecek.'
            '\nKurulum sırasında Windows Update imza ve uygunluğu denetleyecek.'
            '\nYeniden başlatma gerekirse kalan kurulumlar duracak.'
            '\nKurulum öncesi geri yükleme noktası oluşturmanız önerilir.'
            '\n\nOnaylıyor musunuz?',
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )!=QMessageBox.StandardButton.Yes:
            self.all_driver_log.append('Toplu kurulum kullanıcı tarafından onaylanmadı.')
            return
        self._all_driver_install_busy=True
        self.all_driver_progress.setValue(0)
        self.all_driver_log.append(f'{len(selections)} sürücü için yedekleme ve onaylı kurulum başladı.')
        self.all_driver_status.setText('Yedekleme ve Windows Update kurulumu devam ediyor…')
        operation_id=self.operation_begin('driver',f'{len(selections)} sürücü için toplu kurulum')
        worker=DriverBulkInstallWorker(selections,target)
        self._all_driver_install_worker=self.retain_worker(worker)
        outcome={'result':None}
        def step(index,total,message):
            self.all_driver_progress.setValue(round(100*(index-1)/max(1,total)))
            self.all_driver_log.append(f'[{index}/{total}] {message}')
            self.operation_center.update(operation_id,
                                         stage=message,percent=round(100*(index-1)/max(1,total)))
            self.refresh_operations()
        def completed(result):
            outcome['result']=result
            successes=sum(bool(item['ok']) for item in result['results'])
            failures=sum(not item['ok'] for item in result['results'])
            self.operation_finish(operation_id,successes,failures)
            for entry in result['results']:
                self.all_driver_log.append(
                    ('Başarılı: ' if entry['ok'] else 'Başarısız: ')+
                    entry['title']+' · '+entry['status'])
            if result['reboot_required']:
                self.all_driver_log.append('Yeniden başlatma gerekiyor; kalanlar beklemede.')
            self.all_driver_status.setText(
                f'{successes} başarılı · {failures} başarısız · {result["pending"]} beklemede'
                ' · Sürücü sürümlerini yeniden tarayarak doğrulayın.')
            if failures==0 and result['pending']==0:
                self.all_driver_progress.setValue(100)
            self.all_driver_log.append('Yedek klasörü: '+result['backup'])
            self._all_driver_rows=[]
            self.all_driver_table.setRowCount(0)
        def failed(message):
            self.operation_center.log(operation_id,message)
            self.operation_finish(operation_id,0,1)
            self.all_driver_status.setText('Toplu sürücü işlemi başarısız: '+
                                           safe_failure_detail(message,250))
            self.all_driver_log.append(self.all_driver_status.text())
        def finished():
            self._all_driver_install_busy=False
            self._all_driver_install_worker=None
            worker.deleteLater()
        worker.step.connect(step)
        worker.succeeded.connect(completed)
        worker.failed.connect(failed)
        worker.finished.connect(finished)
        worker.start()

    def search_selected_driver_updates(self):
        """Discover WUA metadata only; never download or install by scanning."""
        if sys.platform!='win32':
            QMessageBox.information(self,'Windows gerekli','Sürücü araması yalnızca Windows üzerinde çalışır.')
            return
        if getattr(self,'_driver_discovery_busy',False):return
        device=self.selected_device()
        if not device:return
        self._driver_discovery_busy=True
        self._driver_update_candidates=[]
        self._driver_update_device_id=None
        self.driver_update_note.setText('Windows Update sürücü adayları araştırılıyor · kurulum yapılmıyor…')
        worker=TaskWorker(windows_update_driver_candidates,dict(device))
        self._driver_discovery_worker=self.retain_worker(worker)
        def completed(items):
            self._driver_update_candidates=list(items)
            self._driver_update_device_id=str(device.get('instance_id') or '').casefold()
            if items:
                summary=' | '.join(
                    item['title']+' · '+item['version'] for item in items[:3])
                self.driver_update_note.setText(
                    f'{len(items)} Windows Update sürücü adayı (donanım kimliği eşleşti): '+summary+
                    ' · Kurulum Windows Update tarafından yönetilir; bu tarama hiçbir şeyi yüklemedi.')
            else:
                self.driver_update_note.setText(
                    'Windows Update bu aygıtın donanım kimliğiyle eşleşen güncelleme adayı bildirmedi. '
                    'Bu sonuç başka kaynaklarda uygun sürücü bulunmadığı anlamına gelmez.')
        def failed(message):
            self.driver_update_note.setText(
                'Windows Update adayları araştırılamadı: '+safe_failure_detail(message,220))
        def finished():
            self._driver_discovery_busy=False
            self._driver_discovery_worker=None
            worker.deleteLater()
        worker.succeeded.connect(completed)
        worker.failed.connect(failed)
        worker.finished.connect(finished)
        worker.start()

    def install_selected_windows_driver(self):
        """Ask user to select and authorize one exact WUA candidate."""
        if sys.platform!='win32':
            QMessageBox.information(self,'Windows gerekli','Sürücü kurulumu yalnızca Windows üzerinde desteklenir.')
            return
        if getattr(self,'_driver_discovery_busy',False) or getattr(self,'_driver_update_busy',False) or getattr(self,'_driver_inline_busy',False):
            self.driver_update_note.setText('Önceki sürücü işlemi tamamlanmadan yenisi başlatılamaz.')
            return
        device=self.selected_device()
        if not device:return
        if str(device.get('instance_id') or '').casefold()!=getattr(self,'_driver_update_device_id',None):
            self.driver_update_note.setText('Seçili aygıt için önce Windows Update adaylarını yeniden arayın.')
            return
        candidates=list(getattr(self,'_driver_update_candidates',[]))
        if not candidates:
            self.driver_update_note.setText('Bu aygıt için doğrulanmış Windows Update adayı bulunmadı.')
            return
        choices=[f'{index+1}. {item["title"]} · {item["version"]} · {item["manufacturer"]}'
                 for index,item in enumerate(candidates)]
        choice,accepted=QInputDialog.getItem(
            self,'Windows Update sürücüsü seç','Kurulacak sürücü adayını seçin:',
            choices,0,False)
        if not accepted:return
        candidate=candidates[choices.index(choice)]
        try:
            request=check_update_request(device,candidate)
        except (ValueError,KeyError) as exc:
            self.driver_update_note.setText('Kurulum engellendi: '+safe_failure_detail(exc,220))
            return
        target=USER_DIR/'driver-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        details=(
            'Aygıt: '+str(device.get('name') or device.get('instance_id'))+
            '\nPaket: '+candidate['title']+
            '\nÜretici: '+candidate.get('manufacturer','—')+
            '\nSürüm: '+candidate.get('version','—')+
            '\nDonanım kimliği: '+request['hardware_id']+
            '\nKaynak: Windows Update (Microsoft Update Agent)'+
            '\n\nÖnce tüm üçüncü taraf sürücüleri yedekleyecek:'+
            '\n'+str(target)+
            '\n\nYedek doğrulanırsa yalnızca bu aday indirilecek ve Windows Update tarafından kurulacak.'+
            '\nWindows Update paket imza ve uygunluk denetimlerini uygular.'+
            '\nKurulum yönetici izni veya yeniden başlatma gerektirebilir.'+
            '\n\nİndirme ve kuruluma izin verilsin mi?'
        )
        if QMessageBox.question(
            self,'Sürücü indir ve kur · kullanıcı onayı',details,
            QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )!=QMessageBox.StandardButton.Yes:
            self.driver_update_note.setText('Windows Update sürücü kurulumu onaylanmadı.')
            return
        self.driver_update_note.setText('Yedekleme → Windows Update indirme → kurulum → aygıt kontrolü. İlerleme aşama bazlıdır.')
        def completed(result):
            note='Yedek: '+result['backup']+' · '+result['verification']
            if result['reboot_required']:
                note+=' · Windows yeniden başlatma gerektiriyor (otomatik yeniden başlatılmadı).'
            self.driver_update_note.setText(note)
            self.driver_packages_output.setPlainText(str(result['result']))
            self._driver_update_candidates=[]
            self._driver_update_device_id=None
        def failed(message):
            self.driver_update_note.setText('Windows Update sürücü kurulumu başarısız: '+safe_failure_detail(message,250))
        self.run_driver_inline('Windows Update sürücüsü: yedekleme/indirme/kurulum',
                               install_confirmed_wua_driver,(dict(device),dict(candidate),target),
                               completed,failed)

    def begin_verified_driver_update(self):
        """A local INF is required; discovery links alone never authorize installation."""
        if sys.platform!='win32':
            QMessageBox.information(self,'Windows gerekli','Sürücü kurulumu yalnızca Windows üzerinde desteklenir.')
            return
        if getattr(self,'_driver_update_busy',False) or getattr(self,'_driver_inline_busy',False):
            self.driver_update_note.setText('Önceki sürücü işlemi hâlâ devam ediyor.')
            return
        device=self.selected_device()
        if not device:return
        if not device.get('instance_id'):
            self.driver_update_note.setText('Aygıt kimliği bulunamadı; güvenli kurulum yapılamaz.')
            return
        inf,_=QFileDialog.getOpenFileName(
            self,'Resmî kaynaktan edinilmiş sürücü INF dosyasını seç',
            str(Path.home()),'Sürücü bilgi dosyası (*.inf)')
        if not inf:return
        self._driver_update_busy=True
        self.driver_update_note.setText('Seçili aygıtın donanım kimliği ve CAT dijital imzası doğrulanıyor…')
        worker=TaskWorker(inspect_candidate,Path(inf),dict(device))
        self._driver_update_worker=self.retain_worker(worker)
        outcome={'candidate':None}
        def verified(candidate):
            outcome['candidate']=candidate
        def failed(message):
            self.driver_update_note.setText('Kurulum engellendi: '+safe_failure_detail(message,220))
        def finished():
            self._driver_update_busy=False
            self._driver_update_worker=None
            worker.deleteLater()
            candidate=outcome['candidate']
            if candidate is None:return
            target=USER_DIR/'driver-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
            question=(
                'Seçili aygıt: '+str(device.get('name') or device.get('instance_id'))+
                '\\nINF: '+candidate['inf']+
                '\\nDonanım eşleşmesi: '+', '.join(candidate['matches'][:3])+
                '\\nCAT imzası: Geçerli ('+str(len(candidate['verified_catalogs']))+' katalog)'+
                '\\n\\nÖnce mevcut üçüncü taraf sürücüler şu klasöre yedeklenecek:'+
                '\\n'+str(target)+
                '\\n\\nYedek doğrulanamazsa kurulum yapılmaz.'+
                '\\nWindows son sürücü uygunluğu ve imzayı tekrar denetler.'+
                '\\nBu işlem yönetici izni gerektirebilir. Devam edilsin mi?'
            )
            if QMessageBox.question(
                self,'Güvenli sürücü güncellemesini onayla',question,
                QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )!=QMessageBox.StandardButton.Yes:
                self.driver_update_note.setText('Kurulum kullanıcı tarafından onaylanmadı.')
                return
            self.driver_update_note.setText('Önce sürücüler yedekleniyor; ardından uygunluk yeniden denetlenerek INF kurulacak…')
            def installed(result):
                self.driver_update_note.setText(
                    'PnPUtil sürücü paketi işlemini tamamladı. Yedek: '+result['backup']+
                    ' · '+result.get('verification','Sürücü sürümünü doğrulayın.'))
                self.driver_packages_output.setPlainText(str(result['result']))
            def install_failed(message):
                self.driver_update_note.setText(
                    'Güvenli sürücü işlemi tamamlanamadı: '+safe_failure_detail(message,240))
            self.run_driver_inline('Doğrulanmış sürücü yedekleme ve kurulumu',
                                   backup_then_install,(candidate,target),installed,install_failed)
        worker.succeeded.connect(verified)
        worker.failed.connect(failed)
        worker.finished.connect(finished)
        worker.start()

    def open_selected_device_catalog(self):
        device=self.selected_device()
        if device is None:return
        url=catalog_search_url(device)
        if url:QDesktopServices.openUrl(QUrl(url))
        else:QMessageBox.information(self,'Donanım kimliği gerekli','Bu aygıt için uygun VEN/DEV veya VID/PID kimliği bulunamadı.')

    def open_selected_device_support(self):
        device=self.selected_device()
        if device is None:return
        support=manufacturer_support(device)
        if support:QDesktopServices.openUrl(QUrl(support[1]))
        else:QMessageBox.information(self,'Üretici doğrulanamadı','Üretici için doğrulanmış destek adresi bulunamadı.')
    def open_windows_update(self):
        if sys.platform!='win32':
            QMessageBox.information(self,'Windows gerekli','Windows Update bağlantısı yalnızca Windows üzerinde açılabilir.');return
        QDesktopServices.openUrl(QUrl(WINDOWS_UPDATE_URI))
    def open_driver_catalog(self):
        QDesktopServices.openUrl(QUrl('https://www.catalog.update.microsoft.com/'))
    def inspect_drivers(self):
        self.show_driver_section(1)
        if getattr(self,'_driver_inline_busy',False):
            self.driver_packages_summary.setText(translate('Bir sürücü işlemi hâlâ devam ediyor.',self.language))
            return
        self.driver_packages_table.setRowCount(0)
        self.driver_packages_output.clear()
        def display(data):
            self.driver_packages_output.setPlainText(data)
            entries=parse_driver_package_output(data)
            self.driver_packages_table.setRowCount(len(entries))
            for index, entry in enumerate(entries):
                for col, key in enumerate(('published','original','provider','class','date','version')):
                    self.driver_packages_table.setItem(index,col,QTableWidgetItem(entry.get(key,'—')))
            self.driver_packages_summary.setText(translate(f'{len(entries)} sürücü paketi listelendi.',self.language) if entries else translate('PnPUtil çıktı verdi fakat paket tablosu ayrıştırılamadı; ham çıktıyı inceleyebilirsin.',self.language))
        self.run_driver_inline('Sürücü paketleri taraması',driver_inventory,(),display)

    def backup_drivers(self):
        self.show_driver_section(1)
        if getattr(self,'_driver_inline_busy',False):
            self.driver_packages_summary.setText(translate('Bir sürücü işlemi hâlâ devam ediyor.',self.language))
            return
        dest=QFileDialog.getExistingDirectory(self,'Sürücü yedek klasörü',str(Path.home()))
        if not dest:return
        if QMessageBox.question(self,'Sürücü yedeği',f'PnPUtil üçüncü taraf sürücü paketlerini buraya kopyalayacak:\n{dest}\n\nYönetici izni gerekebilir. Devam edilsin mi?',QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        def done(output):
            self.driver_packages_output.setPlainText(str(output))
            self.driver_packages_summary.setText('Sürücü yedeği tamamlandı: '+dest)
        self.run_driver_inline('Sürücü yedeği',export_drivers,(Path(dest),),done)

    def review_driver_backup(self):
        self.show_driver_section(2)
        if getattr(self,'_backup_inspection_busy',False):
            QMessageBox.information(self,'Sürücü yedeği','Önceki yedek incelemesi devam ediyor.')
            return
        folder=QFileDialog.getExistingDirectory(self,'Sürücü yedeği klasörünü seç',str(Path.home()))
        if not folder:return
        self._backup_inspection_busy=True
        root=Path(folder)
        self.driver_backup_summary.setText('Sürücü yedeği arka planda inceleniyor…')
        def inspect_folder():
            return [inspect_inf(p,root) for p in list_backup_infs(root)]
        worker=TaskWorker(inspect_folder)
        self.backup_inspection_worker=self.retain_worker(worker)
        def completed(records):
            self.driver_backup_root=root;self.driver_backup_records=records
            table=self.driver_backup_table;table.setRowCount(len(records))
            for i,entry in enumerate(records):
                for j,value in enumerate((entry['relative'],f"{entry['size']//1024} KB",', '.join(entry['hardware_ids'][:2]) or 'Tanımlanamıyor')):
                    table.setItem(i,j,QTableWidgetItem(str(value)))
            self.driver_backup_summary.setText(f'{len(records)} INF paketi • {folder}')
            self.driver_backup_info.setPlainText('Detayları görmek için bir INF dosyası seçin.')
        def failed(message):
            self.driver_backup_summary.setText('Yedek incelenemedi: '+message[:250])
            QMessageBox.warning(self,'Sürücü yedeği incelenemedi',message)
        def finished():
            self._backup_inspection_busy=False
            self.backup_inspection_worker=None
            worker.deleteLater()
        worker.succeeded.connect(completed)
        worker.failed.connect(failed)
        worker.finished.connect(finished)
        worker.start()

    def selected_driver_backup(self):
        row=self.driver_backup_table.currentRow()
        if 0<=row<len(self.driver_backup_records):return self.driver_backup_records[row]
        return None

    def update_driver_backup_info(self):
        record=self.selected_driver_backup()
        if not record:
            self.driver_backup_info.clear();return
        self.driver_backup_info.setPlainText('Dosya: '+record['relative']+'\nDonanım kimlikleri: '+(', '.join(record['hardware_ids']) or 'Yok')+'\n'+signature_status(Path(record['path'])))

    def restore_selected_driver_backup(self):
        record=self.selected_driver_backup()
        if not record:
            self.driver_backup_summary.setText('Önce listeden bir INF dosyası seçin.');return
        if not record['hardware_ids']:
            self.driver_backup_summary.setText('Bu INF dosyasında tanınan donanım kimliği bulunamadı.');return
        root=self.driver_backup_root
        def got_devices(devices):
            matches=match_connected_hardware(record['hardware_ids'],devices)
            if not matches:
                self.driver_backup_summary.setText('Seçilen INF için bağlı aygıtlarla eşleşen donanım kimliği bulunamadı.');return
            question=('Seçilen yerel INF: '+record['relative']+'\n\nEşleşen cihazlar:\n'+'\n'.join(matches[:10])+'\n\n'
                      'PnPUtil sürücü imzasını ve geçerliliğini denetler. Sürücü değişikliği donanımı etkileyebilir.\n'
                      'Önceden sistem geri yükleme noktası oluşturmanız önerilir. Kurulsun mu?')
            if QMessageBox.question(self,'Sürücü kurulumunu onayla',question,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
            def installed(result):
                self.driver_backup_summary.setText('Sürücü işlemi tamamlandı; ayrıntılar paket çıktısında.')
                self.driver_packages_output.setPlainText(str(result))
            self.run_driver_inline('Onaylı sürücü kurulumu',install_matched_inf,(Path(record['path']),root,matches,devices),installed)
        self.run_driver_inline('Donanım uygunluk kontrolü',device_inventory,(),got_devices)

    def tools(self,l):
        self.title(l,'Sistem Araçları','Windows yönetim sayfalarına güvenli erişim ve salt okunur sistem raporları.')
        actions=hbox(8)
        for text,uri in [('Başlangıç','ms-settings:startupapps'),('Depolama','ms-settings:storagesense'),('Windows Update','ms-settings:windowsupdate'),('Windows hakkında','ms-settings:about')]:
            actions.addWidget(button(text,lambda _checked=False,u=uri:self.open_windows_uri(u)))
        actions.addStretch();l.addLayout(actions)
        row=hbox()
        row.addWidget(button('Ayrıntıları yenile',self.refresh_system_details))
        row.addWidget(button('Bilgileri kopyala',self.copy_system_details))
        row.addWidget(button('Ayrıntılı JSON raporu kaydet',self.export_system_details))
        row.addStretch();l.addLayout(row)
        l.addWidget(label('Windows, işlemci, bellek, ekran kartı, diskler, anakart, BIOS, ağ ve TPM bilgileri · Salt okunur',11,muted=True))
        self.system_detail_view=QTextEdit()
        self.system_detail_view.setReadOnly(True)
        self.system_detail_view.setMinimumHeight(340)
        self.system_detail_view.setPlainText('Ayrıntılı bilgileri görüntülemek için “Ayrıntıları yenile” seçeneğini kullanın.')
        l.addWidget(self.system_detail_view)
        legacy=hbox()
        legacy.addWidget(button('Sistem raporunu önizle',self.preview_report))
        legacy.addWidget(button('JSON raporu kaydet',self.report,True))
        legacy.addStretch();l.addLayout(legacy)
    def refresh_system_details(self):
        self._system_details_report=detailed_system_report()
        self.system_detail_view.setPlainText(formatted_system_report(self._system_details_report))

    def copy_system_details(self):
        if not hasattr(self,'_system_details_report'):
            self.refresh_system_details()
        QApplication.clipboard().setText(formatted_system_report(self._system_details_report))

    def export_system_details(self):
        if not hasattr(self,'_system_details_report'):
            self.refresh_system_details()
        target,_=QFileDialog.getSaveFileName(self,'Ayrıntılı sistem raporu',str(Path.home()/'RunDows-sistem-ayrintili.json'),'JSON (*.json)')
        if not target:return
        try:
            Path(target).write_text(json.dumps(self._system_details_report,ensure_ascii=False,indent=2),encoding='utf-8')
        except OSError as exc:
            QMessageBox.warning(self,'Rapor kaydedilemedi',safe_failure_detail(exc))

    def open_windows_uri(self,uri):
        allowed={'ms-settings:startupapps','ms-settings:storagesense','ms-settings:windowsupdate','ms-settings:about'}
        if uri not in allowed:
            QMessageBox.warning(self,'Bağlantı','Bilinmeyen Windows ayar bağlantısı.');return
        if sys.platform!='win32':
            QMessageBox.information(self,'Windows','Bu bağlantı yalnızca Windows üzerinde açılabilir.');return
        try:os.startfile(uri)
        except OSError as exc:QMessageBox.warning(self,'Windows',str(exc))
    def preview_report(self):
        try:QMessageBox.information(self,'Sistem raporu',json.dumps(system_report(),ensure_ascii=False,indent=2)[:12000])
        except Exception as exc:QMessageBox.warning(self,'Sistem raporu',str(exc))
    def report(self):
        dest,_=QFileDialog.getSaveFileName(self,'Sistem raporu',str(Path.home()/'RunDows-sistem.json'),'JSON (*.json)')
        if not dest:return
        try:
            Path(dest).write_text(json.dumps(system_report(),ensure_ascii=False,indent=2),encoding='utf-8')
            save_event('report','Kaydedildi',dest)
            QMessageBox.information(self,'Rapor',dest)
        except OSError as exc:QMessageBox.warning(self,'Rapor',str(exc))
    def wizard(self,l):
        self.title(l, 'Windows Kurulum Asistanı', 'Kurulumun her adımını ilgili menüden tamamla ve ilerlemeni kaydet.')
        self.wizard_steps = [
            ('Sistem kontrolü', 6, 'Sistem raporunu incele; boş disk alanı ve Windows sürümünü doğrula.'),
            ('Kurulum profili', 3, 'Mevcut profili içe aktar veya bir kurulum profili oluştur.'),
            ('Program kurulumu', 1, 'Profildeki uygulamaları incele ve yalnızca istediklerini kur.'),
            ('Güncellemeler', 2, 'Uygun programları tara ve seçtiğin güncellemeleri onayla.'),
            ('Dosya ve ayarlar', 4, 'Arşiv içeriğini önizle; geri yüklemeden önce dosyaları kontrol et.'),
            ('Sürücü kontrolü', 5, 'Donanımı tara, eksikleri incele, uyumlu sürücüleri doğrula.'),
            ('Windows ayarları', 6, 'Depolama ve başlangıç uygulamaları tercihlerini gözden geçir.'),
            ('Sonuç ve işlem geçmişi', 8, 'İşlem geçmişini kontrol et; tamamlanmayan işleri not al.'),
        ]
        self.wizard_checks=[]
        self.wizard_activity_labels=[]
        self.wizard_event_types=[
            set(), {'profile'}, {'install'}, {'upgrade'}, {'backup','restore','files'},
            {'driver','driver_backup'}, set(), set()
        ]
        l.addWidget(label('KONTROL LİSTESİ  •  Adımları tamamladıktan sonra işaretle',10,muted=True))
        top=hbox(10)
        self.wizard_summary=label('',11,muted=True)
        top.addWidget(self.wizard_summary,1)
        top.addWidget(button('İlerlemeyi sıfırla',self.reset_wizard_state))
        l.addLayout(top)
        self.wizard_progress=QProgressBar()
        self.wizard_progress.setRange(0,len(self.wizard_steps))
        self.wizard_progress.setTextVisible(True)
        l.addWidget(self.wizard_progress)
        done=self.load_wizard_state()
        for k,(name,page,description) in enumerate(self.wizard_steps):
            row=hbox(12)
            row.setContentsMargins(16,10,16,10)
            check=QCheckBox()
            check.setMinimumWidth(24)
            check.setChecked(k in done)
            check.setAccessibleName(f'{name} tamamlandı')
            check.setToolTip('Bu adımı tamamladığını onayla; işlemler otomatik başlatılmaz')
            check.toggled.connect(lambda _checked: self.save_wizard_state())
            self.wizard_checks.append(check)
            row.addWidget(check)
            details=vbox(3)
            details.addWidget(label(f'{k+1:02d}  {name}',13,True))
            details.addWidget(label(description,10,muted=True))
            activity=label('İşlem kaydı kontrol ediliyor…',9,muted=True)
            details.addWidget(activity)
            self.wizard_activity_labels.append(activity)
            row.addLayout(details,1)
            row.addWidget(button('İncele  →',lambda _=False,n=page:self.switch(n)))
            l.addWidget(panel(row))
        self.wizard_next=button('İlk tamamlanmamış adımı aç  →',self.go_to_next_wizard_step,True)
        l.addWidget(self.wizard_next)
        l.addWidget(label('Her adım ilgili çalışan araca götürür. Tamamlanma işareti manuel onaydır; otomatik sistem değişikliği yapılmaz.',10,muted=True))
        self.update_wizard_progress()
        self.refresh_wizard_activity()

    def refresh_wizard_activity(self):
        if not hasattr(self,'wizard_activity_labels'):
            return
        events=load_events()
        for i,widget in enumerate(self.wizard_activity_labels):
            event_types=self.wizard_event_types[i]
            if not event_types:
                widget.setText('Bu adım için manuel doğrulama gerekir.')
                continue
            matches=[event for event in events if str(event.get('type','')).lower() in event_types]
            widget.setText(f'İşlem geçmişinde {len(matches)} ilgili kayıt var; tamamlanmayı sen onaylarsın.' if matches else 'Henüz ilgili işlem kaydı yok; adımı kontrol et.')
        self.apply_language()

    def load_wizard_state(self):
        try:
            state=json.loads((USER_DIR/'wizard-state.json').read_text(encoding='utf-8'))
            if not isinstance(state,dict) or not isinstance(state.get('completed'),list):return set()
            count=len(getattr(self,'wizard_steps',[]))
            return {n for n in state['completed'] if type(n) is int and 0<=n<count}
        except (OSError,ValueError,TypeError):return set()

    def update_wizard_progress(self):
        completed=[i for i,check in enumerate(self.wizard_checks) if check.isChecked()]
        self.wizard_progress.setValue(len(completed))
        self.wizard_summary.setText(f'{len(completed)}/{len(self.wizard_steps)} adım tamamlandı')
        self.wizard_next.setText('Tüm adımlar işaretlendi ✓' if len(completed)==len(self.wizard_steps) else 'İlk tamamlanmamış adımı aç  →')
        self.wizard_next.setEnabled(len(completed)<len(self.wizard_steps))
        return completed

    def go_to_next_wizard_step(self):
        for i,check in enumerate(self.wizard_checks):
            if not check.isChecked():
                self.switch(self.wizard_steps[i][1]);return

    def reset_wizard_state(self):
        if QMessageBox.question(self,'Kurulum ilerlemesi','İşaretlenen tüm adımlar sıfırlansın mı?')!=QMessageBox.StandardButton.Yes:return
        for check in self.wizard_checks:
            check.blockSignals(True);check.setChecked(False);check.blockSignals(False)
        self.save_wizard_state()
        save_event('wizard','İlerleme sıfırlandı','Kurulum adımları')

    def save_wizard_state(self):
        completed=self.update_wizard_progress()
        try:
            USER_DIR.mkdir(parents=True,exist_ok=True)
            target=USER_DIR/'wizard-state.json';tmp=target.with_suffix('.tmp')
            tmp.write_text(json.dumps({'schema':1,'completed':completed},ensure_ascii=False),encoding='utf-8')
            tmp.replace(target)
        except OSError as exc:
            self.statusBar().showMessage(f'Kurulum adımları kaydedilemedi: {exc}',7000)

    def history(self,l):
        self.title(l,'İşlem Geçmişi','İşlem kayıtlarını ara, filtrele ve CSV olarak dışa aktar.')
        controls=hbox(9)
        self.history_search=QLineEdit();self.history_search.setPlaceholderText('İşlem veya ayrıntıda ara…')
        self.history_search.textChanged.connect(self.refresh_history)
        controls.addWidget(self.history_search,2)
        self.history_filter=QComboBox()
        self.history_filter.addItems(['Tüm sonuçlar','Başarılı','Başarısız'])
        self.history_filter.currentIndexChanged.connect(self.refresh_history)
        controls.addWidget(self.history_filter,1);l.addLayout(controls)
        self.history_table=self.placeholder_table(['Tarih','İşlem','Ayrıntı','Sonuç']);l.addWidget(self.history_table)
        self.history_counter=label('',10,muted=True);l.addWidget(self.history_counter)
        actions=hbox();actions.addWidget(button('Geçmişi yenile',self.refresh_history));actions.addWidget(button('Görünenleri CSV dışa aktar',self.export_history,True));actions.addStretch();l.addLayout(actions)
        self.visible_history=[];self.refresh_history()
    def refresh_history(self,*args):
        if not hasattr(self,'history_table'):return
        query=self.history_search.text().strip().casefold() if hasattr(self,'history_search') else ''
        state=self.history_filter.currentIndex() if hasattr(self,'history_filter') else 0
        from rundows.utils.history import filter_events
        self.visible_history=filter_events(load_events(),query,state)
        table=self.history_table;table.setRowCount(0)
        for entry in self.visible_history:
            n=table.rowCount();table.insertRow(n)
            for j,value in enumerate([entry.get('date',''),entry.get('type',''),entry.get('detail',''),entry.get('status','')]):
                table.setItem(n,j,QTableWidgetItem(translate(str(value or ''),self.language) if j in (1,2,3) else str(value or '')))
        if hasattr(self,'history_counter'):self.history_counter.setText(translate(f'{len(self.visible_history)} kayıt gösteriliyor',self.language))
    def export_history(self):
        if not self.visible_history:
            QMessageBox.information(self,'İşlem Geçmişi','Dışa aktarılacak kayıt yok.');return
        dest,_=QFileDialog.getSaveFileName(self,'İşlem geçmişini dışa aktar',str(Path.home()/'RunDows-islem-gecmisi.csv'),'CSV (*.csv)')
        if not dest:return
        try:
            from rundows.utils.history import export_events_csv
            export_events_csv(Path(dest),self.visible_history)
            QMessageBox.information(self,'Dışa aktarıldı',f'{len(self.visible_history)} kayıt kaydedildi.')
        except OSError as exc:QMessageBox.warning(self,'Dışa aktarma hatası',str(exc))
    def settings(self,l):
        self.title(l,'Ayarlar','Görünüm ve kayıt alanı tercihleri.')
        appearance=vbox(12)
        appearance.addWidget(label('Görünüm',14,True))
        appearance.addWidget(label('Uygulamanın görünümünü seç.',10,muted=True))
        theme_row=hbox(10)
        self.light_theme_button=button('☀  Açık tema',lambda:self.set_theme('light'))
        self.dark_theme_button=button('☾  Koyu tema',lambda:self.set_theme('dark'))
        theme_row.addWidget(self.light_theme_button)
        theme_row.addWidget(self.dark_theme_button)
        theme_row.addStretch()
        appearance.addLayout(theme_row)
        appearance.addWidget(label('Seçimin otomatik kaydedilir ve sonraki açılışta korunur.',10,muted=True))
        l.addWidget(panel(appearance))
        self.refresh_theme_controls()
        row=hbox(10);row.addWidget(button('Veri klasörünü aç',self.open_data_dir))
        row.addWidget(button('İşlem geçmişini aç',lambda:self.switch(8)))
        row.addStretch();l.addLayout(row)
        lang_row=hbox(10)
        lang_row.addWidget(label('Dil / Language',12,True))
        self.language_combo=QComboBox()
        self.language_combo.addItem('Türkçe', 'tr')
        self.language_combo.addItem('English', 'en')
        self.language_combo.setCurrentIndex(1 if self.language=='en' else 0)
        self.language_combo.currentIndexChanged.connect(lambda _:self.set_language(self.language_combo.currentData()))
        lang_row.addWidget(self.language_combo)
        lang_row.addStretch();l.addLayout(lang_row)
        self.grid(l,[
            self.tile('Güvenlik','Riskli işlemlerde kullanıcı onayı',action=self.show_security_info),
            self.tile('Kayıt dizini',str(USER_DIR),action=self.open_data_dir),
            self.tile('Program güncellemeleri','Kullanıcı tarafından başlatılır',action=lambda:self.switch(2))
        ])
        row=hbox(10)
        row.addWidget(button('RunDows güncellemelerini denetle',self.check_self_update,True))
        row.addStretch();l.addLayout(row)
        l.addWidget(label('RunDows güncellemeleri yalnızca imza ve dosya bütünlüğü doğrulanırsa kurulabilir.',10,muted=True))
        l.addWidget(label('RunDows v'+APP_VERSION+'  •  Kur. Güncelle. Hazırla.',10,muted=True))
    def set_language(self,language):
        if language not in ('tr','en'):
            return
        self.language=language
        self.prefs.setValue('language',language)
        self.apply_language()
        self.refresh_localized_views()

    def apply_language(self):
        # Keep the original Turkish text so switching languages is reversible.
        widgets=self.findChildren(QLabel)+self.findChildren(QPushButton)+self.findChildren(QCheckBox)
        for widget in widgets:
            original=widget.property('rundows_tr_text')
            displayed=widget.property('rundows_last_translation')
            current=widget.text()
            # Refresh original text when a worker or page changes the label.
            if original is None or (displayed is not None and current != displayed):
                original=current
                widget.setProperty('rundows_tr_text',original)
            translated=translate(original,self.language)
            widget.setText(translated)
            widget.setProperty('rundows_last_translation',translated)
            tooltip=widget.toolTip()
            if tooltip:
                original_tip=widget.property('rundows_tr_tooltip')
                if original_tip is None:
                    original_tip=tooltip
                    widget.setProperty('rundows_tr_tooltip',original_tip)
                widget.setToolTip(translate(original_tip,self.language))
        # Combo item labels and table headers are not QLabel descendants.
        for field in self.findChildren(QLineEdit):
            original=field.property('rundows_tr_placeholder')
            if original is None:
                original=field.placeholderText()
                field.setProperty('rundows_tr_placeholder',original)
            field.setPlaceholderText(translate(original,self.language))
        for field in self.findChildren(QTextEdit):
            original=field.property('rundows_tr_placeholder')
            if original is None:
                original=field.placeholderText()
                field.setProperty('rundows_tr_placeholder',original)
            field.setPlaceholderText(translate(original,self.language))
        for combo in self.findChildren(QComboBox):
            previous_blocked=combo.blockSignals(True)
            for index in range(combo.count()):
                original=combo.itemData(index, Qt.ItemDataRole.UserRole + 12)
                if original is None:
                    original=combo.itemText(index)
                    combo.setItemData(index,original,Qt.ItemDataRole.UserRole + 12)
                combo.setItemText(index,translate(original,self.language))
            combo.blockSignals(previous_blocked)
        for table in self.findChildren(QTableWidget):
            for index in range(table.columnCount()):
                item=table.horizontalHeaderItem(index)
                if item is not None:
                    original=item.data(Qt.ItemDataRole.UserRole + 12)
                    if original is None:
                        original=item.text()
                        item.setData(Qt.ItemDataRole.UserRole + 12,original)
                    item.setText(translate(original,self.language))
        if hasattr(self,'language_combo'):
            self.language_combo.blockSignals(True)
            self.language_combo.setCurrentIndex(1 if self.language=='en' else 0)
            self.language_combo.blockSignals(False)

    def refresh_localized_views(self):
        """Repaint cached results only; never trigger a system scan on language change."""
        if hasattr(self,'operation_table'):
            self.refresh_operations()
        if hasattr(self,'history_table'):
            previous_row=self.history_table.currentRow()
            old_entries=getattr(self,'visible_history',[])
            selected=old_entries[previous_row] if 0<=previous_row<len(old_entries) else None
            self.refresh_history()
            if selected is not None:
                for row,entry in enumerate(self.visible_history):
                    if entry is selected or (
                        entry.get('date')==selected.get('date')
                        and entry.get('type')==selected.get('type')
                        and entry.get('detail')==selected.get('detail')
                        and entry.get('status')==selected.get('status')):
                        self.history_table.setCurrentCell(row,0)
                        self.history_table.selectRow(row)
                        break
        if hasattr(self,'device_table') and hasattr(self,'device_records'):
            previous_row=self.device_table.currentRow()
            previous_records=getattr(self,'visible_device_records',[])
            selected=previous_records[previous_row] if 0<=previous_row<len(previous_records) else None
            self.render_devices()
            if selected is not None:
                for row,device in enumerate(self.visible_device_records):
                    if device is selected or (selected.get('instance_id') and device.get('instance_id')==selected.get('instance_id')):
                        self.device_table.setCurrentCell(row,0)
                        self.device_table.selectRow(row)
                        self.show_device_details()
                        break
        if hasattr(self,'upgrades_table') and hasattr(self,'available_upgrades'):
            previous_row=self.upgrades_table.currentRow()
            previous_items=self.visible_upgrades()
            selected_id=previous_items[previous_row]['id'] if 0<=previous_row<len(previous_items) else None
            self.render_upgrades()
            if selected_id:
                for row,item in enumerate(self.visible_upgrades()):
                    if item['id']==selected_id:
                        self.upgrades_table.setCurrentCell(row,1)
                        self.upgrades_table.selectRow(row)
                        break

    def translate_dialog(self,title,message,kind='information'):
        caption=translate(title,self.language)
        detail=translate(message,self.language)
        method=getattr(QMessageBox,kind)
        method(self,caption,detail)

    def show_language_info(self):
        QMessageBox.information(self,'RunDows dil ayarı',
            'RunDows Türkçe ve İngilizce dil seçeneklerini destekler.\\n\\n'
            'Dil tercihini Ayarlar bölümünden değiştirebilirsin.')

    def show_security_info(self):
        QMessageBox.information(self,'RunDows güvenlik ayarları',
            'Riskli sistem işlemleri kullanıcı onayı gerektirir.\\n\\n'
            'RunDows güncellemelerinde Ed25519 imzası ve SHA-256 dosya özeti '
            'doğrulanmadan kurulum başlatılmaz.\\n\\n'
            'Bu güvenlik kontrolleri Ayarlar bölümünden kapatılamaz.')

    def check_self_update(self):
        if getattr(self,'self_update_worker',None) is not None and self.self_update_worker.isRunning():
            QMessageBox.information(self,'RunDows','Güncelleme kontrolü devam ediyor.')
            return
        self.self_update_worker=self.retain_worker(SelfUpdateWorker(current=APP_VERSION,parent=self))
        self.self_update_worker.finished_check.connect(self.on_self_update_found)
        self.self_update_worker.start()
        self.statusBar().showMessage('RunDows: yeni sürüm aranıyor...')
    def on_self_update_found(self,update,error):
        if error:
            self.statusBar().showMessage('RunDows güncelleme kontrolü başarısız.',8000)
            QMessageBox.warning(self,translate('Güncelleme kontrolü başarısız',self.language),safe_failure_detail(error))
            return
        if update is None:
            self.statusBar().showMessage('RunDows güncel.',7000)
            QMessageBox.information(self,'RunDows','Daha yeni bir RunDows sürümü bulunamadı.')
            return
        version=update['version']
        choice=QMessageBox.question(
            self,'Yeni RunDows sürümü',
            f'RunDows {version} bulundu. Kurulum dosyası indirildikten sonra imza ve SHA-256 doğrulanacak.\\n'
            'İndirmeye başlamak istiyor musun?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if choice!=QMessageBox.StandardButton.Yes:
            self.statusBar().showMessage('Güncelleme indirmesi iptal edildi.',5000)
            return
        self.self_update_worker=self.retain_worker(SelfUpdateWorker(update=update,parent=self))
        self.self_update_worker.finished_check.connect(self.on_self_update_result)
        self.self_update_worker.start()
        self.statusBar().showMessage(f'RunDows {version} indiriliyor ve doğrulanıyor...')
    def on_self_update_result(self,result,error):
        if error:
            self.statusBar().showMessage('RunDows güncelleme doğrulaması başarısız.',8000)
            QMessageBox.warning(self,translate('Güncelleme engellendi',self.language),translate('Kurulum engellendi: ',self.language)+safe_failure_detail(error))
            return
        if result is None:
            QMessageBox.warning(self,'RunDows','İndirilen güncelleme bulunamadı.')
            return
        from rundows.updater.verification import verify_installer
        import shutil
        installer=Path(result['installer'])
        version=result['update']['version']
        choice=QMessageBox.question(self,'Doğrulanmış RunDows güncellemesi',
            f'RunDows {version} indirildi ve Ed25519 imzası doğrulandı.\\n'
            'Kurulum dosyasını açmak istiyor musun? (Kurulum Windows onayı isteyebilir.)',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if choice!=QMessageBox.StandardButton.Yes:
            shutil.rmtree(installer.parent,ignore_errors=True)
            return
        try:
            verify_installer(installer,installer.with_name(f'RunDows-{version}-manifest.json'),
                installer.with_name(f'RunDows-{version}-manifest.json.sig'),
                expected_tag=result['update']['tag'])
            if sys.platform!='win32':
                raise RuntimeError('Kurulum yalnızca Windows üzerinde açılabilir.')
            os.startfile(str(installer))
        except Exception as exc:
            shutil.rmtree(installer.parent,ignore_errors=True)
            QMessageBox.warning(self,translate('Güncelleme engellendi',self.language),translate('Kurulum başlatılamadı: ',self.language)+safe_failure_detail(exc))
            return
        # Exit only after installer launch and updater QThread have both finished.
        # Quitting in the result signal can destroy a still-running QThread.
        worker=getattr(self,'self_update_worker',None)
        if worker is not None and worker.isRunning():
            worker.finished.connect(lambda: QApplication.instance().quit())
        else:
            QApplication.instance().quit()
    def retain_worker(self,worker):
        """Keep QThread alive until finished, even if a result handler starts its successor."""
        if not hasattr(self,'_retained_workers'):
            self._retained_workers=set()
        self._retained_workers.add(worker)
        worker.setParent(self)
        worker.finished.connect(lambda w=worker:self._retained_workers.discard(w))
        return worker

    def closeEvent(self,event):
        # Never destroy a QThread while Windows/winget/backup work is still active.
        # Do not forcibly terminate a subprocess, installer, or driver operation.
        active=[]
        for name in ('_active_task','_driver_inline_task','_driver_update_worker','_driver_discovery_worker','_all_driver_scan_worker','_all_driver_install_worker','backup_inspection_worker',
                     'installer_worker','scan_worker','upgrade_worker','catalog_scan_worker',
                     'remote_search_worker','dynamic_logo_worker','icon_worker',
                     'inventory_worker','devices_worker','self_update_worker'):
            worker=getattr(self,name,None)
            if isinstance(worker,QThread):
                try:
                    if worker.isRunning():active.append(name)
                except RuntimeError:
                    continue  # Qt object already released
        for worker in self.findChildren(QThread):
            try:
                if worker.isRunning():active.append('background thread')
            except RuntimeError:
                continue
        if active:
            event.ignore()
            QMessageBox.information(self,translate('İşlem devam ediyor',self.language),
                translate('Devam eden işlemler bitmeden RunDows kapatılamaz. İşlem tamamlanınca tekrar deneyin.',self.language))
            return
        super().closeEvent(event)

    def open_data_dir(self):
        USER_DIR.mkdir(parents=True,exist_ok=True)
        if sys.platform!='win32':
            QMessageBox.information(self,'Veri klasörü',str(USER_DIR));return
        try:os.startfile(str(USER_DIR))
        except OSError as exc:QMessageBox.warning(self,'Veri klasörü',str(exc))

def main():
    app=QApplication(sys.argv);app.setApplicationName('RunDows');app.setStyle('Fusion')
    win=Main();win.show();return app.exec()

if __name__=='__main__':sys.exit(main())
