"""Safe Windows operations for RunDows. All mutating operations require UI confirmation."""
import json, os, platform, re, shutil, subprocess, sys, zipfile, hashlib
from datetime import datetime
from pathlib import Path

USER_DIR = Path(os.getenv('APPDATA') or Path.home())/'RunDows'
PKG = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._+\-]{1,180}$')
MAX_FILES=10000
MAX_BYTES=8*1024*1024*1024

def validate_profile_folders(folders):
    """Paths are reference-only; never read or copy their contents from a profile."""
    if not isinstance(folders, list) or len(folders)>30:
        raise ValueError('Geçersiz klasör tercihleri')
    result=[]
    for folder in folders:
        if not isinstance(folder,str) or not folder or len(folder)>512 or '\x00' in folder or any(ord(c)<32 for c in folder):
            raise ValueError('Geçersiz klasör yolu')
        if folder not in result:result.append(folder)
    return result

def list_profiles(directory=None):
    directory = Path(directory) if directory is not None else USER_DIR/'profiles'
    result=[]
    if not directory.exists():return result
    for path in sorted(directory.glob('*.json')):
        if path.is_symlink() or not path.is_file():continue
        try:
            data=read_profile(path)
            result.append((path,data))
        except (ValueError,OSError,TypeError,KeyError):continue
    return result

def write_profile(path, data):
    packages=data.get('packages',[])
    if not isinstance(packages,list) or len(packages)>2000 or any(not isinstance(x,str) or not PKG.fullmatch(x) for x in packages):
        raise ValueError('Geçersiz paket kimliği veya çok fazla paket')
    name=data.get('name','Kurulum profili')
    if not isinstance(name,str) or len(name)>100:raise ValueError('Geçersiz profil adı')
    folders=validate_profile_folders(data.get('folders', []))
    obj={'application':'RunDows','schema':2,'name':name,'packages':sorted(set(packages)),'folders':folders}
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    return obj

def read_profile(path):
    if path.stat().st_size>1024*1024:raise ValueError('Profil çok büyük')
    obj=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(obj,dict) or obj.get('application')!='RunDows' or obj.get('schema') not in (1,2):raise ValueError('RunDows profil dosyası değil')
    pkgs=obj.get('packages')
    if not isinstance(pkgs,list) or len(pkgs)>2000 or any(not isinstance(x,str) or not PKG.fullmatch(x) for x in pkgs):raise ValueError('Geçersiz paketler')
    obj['name']=str(obj.get('name') or 'İçe aktarılan profil')[:100]
    obj['folders']=validate_profile_folders(obj.get('folders', []))
    return obj

FRIENDLY_APPX_NAMES = {
    '5319275a.whatsappdesktop': 'WhatsApp',
    'appup.intelgraphicsexperience': 'Intel Graphics Experience',
    'clipchamp.clipchamp': 'Clipchamp',
    'creativetechnologyltd.soundblasterconnect': 'Sound Blaster Connect',
    'microsoft.microsoftofficehub': 'Microsoft 365',
    'microsoft.windowscalculator': 'Hesap Makinesi',
    'microsoft.windowsnotepad': 'Not Defteri',
    'microsoft.windowsterminal': 'Windows Terminal',
    'microsoft.microsoftstickyNotes'.casefold(): 'Yapışkan Notlar',
    'microsoft.windowsphotos': 'Microsoft Fotoğraflar',
    'microsoft.paint': 'Paint',
    'microsoftcorporationii.winappruntimesingleton': 'Windows App Runtime',
    'microsoftcorporationii.winappruntime.main.1.8': 'Windows App Runtime 1.8',
    'microsoftcorporationii.winappruntime.main.2': 'Windows App Runtime 2',
    'microsoftcorporationii.winappruntime.singleton': 'Windows App Runtime Singleton',
    'microsoftwindows.client.webexperience': 'Windows Web Experience Pack',
    'microsoftwindows.crossdevice': 'Windows Cross Device Experience',
    'winrar.shellextension': 'WinRAR Shell Extension',
    'adobeacrobatdccoreapp': 'Adobe Acrobat Core',
    'microsoft.windows.cbspreview': 'Windows CBS Preview',
    'windows.printdialog': 'Windows Print Dialog',
}

def display_installed_publisher(item):
    """Shorten certificate distinguished names for display; retain original metadata."""
    raw=str(item.get('publisher') or '').strip()
    # A publisher GUID is not a human-readable company name.
    if re.fullmatch(r'[0-9a-fA-F]{8}-[0-9a-fA-F-]{27,}',raw):
        return 'Yayıncı bilgisi belirtilmemiş'
    if not raw.startswith(('CN=', 'cn=')):
        return raw
    match=re.search(r'(?:^|,)\s*O=([^,]+)',raw,re.IGNORECASE)
    if match:
        return match.group(1).strip()
    match=re.match(r'CN=([^,]+)',raw,re.IGNORECASE)
    return match.group(1).strip() if match else raw


def protected_appx(item):
    """Conservatively protect clearly internal Windows Appx records."""
    if not str(item.get('source','')).startswith('Microsoft Store / Appx'):
        return False
    name=str(item.get('name') or '').casefold()
    return name.startswith(('microsoft.windows.', 'microsoft.net.native.',
                            'microsoft.vclibs.', 'microsoft.ui.xaml.',
                            'microsoft.aad.', 'microsoft.accountscontrol',
                            'microsoft.bioenrollment', 'microsoft.cred',
                            'microsoft.desktopappinstaller'))


def readable_system_package_name(name):
    """Format known Microsoft component IDs without claiming an unverified app title."""
    value=str(name or '').strip()
    lower=value.casefold()
    prefixes=('microsoft.windows.', 'microsoft.')
    prefix=next((x for x in prefixes if lower.startswith(x)), None)
    if prefix is None:
        return value
    component=value[len(prefix):]
    if not component or not re.fullmatch(r'[A-Za-z0-9._-]{3,120}', component):
        return value
    formatted=re.sub(r'(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', component.replace('.', ' · '))
    return ('Windows bileşeni · ' if prefix=='microsoft.windows.' else 'Microsoft bileşeni · ')+formatted


def display_installed_name(item):
    """A display-only Appx alias; never replace package identity used for removal."""
    original=str(item.get('name') or '').strip()
    if not str(item.get('source','')).startswith('Microsoft Store / Appx'):
        return original
    return (str(item.get('display_name') or '').strip()
            or FRIENDLY_APPX_NAMES.get(original.casefold())
            or readable_system_package_name(original))


def installed_display_sort_key(item):
    """Sort by the name shown to users, with Turkish letters grouped naturally."""
    import unicodedata
    value=display_installed_name(item).strip()
    # Unidentified GUID package names are identifiers, not alphabetic app names.
    unidentified=bool(re.fullmatch(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}',value))
    order={'ç':'c~','ğ':'g~','ı':'i','i':'i~','ö':'o~','ş':'s~','ü':'u~'}
    folded=''.join(order.get(c,c) for c in value.lower())
    folded=unicodedata.normalize('NFKD',folded)
    folded=''.join(c for c in folded if not unicodedata.combining(c))
    return (1 if unidentified else 0, folded, value.casefold(), str(item.get('package_full_name') or item.get('id') or '').casefold())


def possible_duplicate_names(items):
    """Flag similar installed names, but never merge or delete install records."""
    groups={}
    for item in items:
        # Different Appx package versions/architectures are not duplicate installs.
        if str(item.get('source','')).startswith('Microsoft Store / Appx'):
            continue
        name=display_installed_name(item).casefold().replace(' ', '')
        if name:
            groups.setdefault(name,[]).append(item)
    return {name for name,group in groups.items() if len(group)>1}


def installed_source_kind(item):
    """A conservative inventory category, not proof of original download channel."""
    if item.get('system') or protected_appx(item):
        return 'system'
    if str(item.get('source','')).startswith('Microsoft Store / Appx'):
        return 'store'
    return 'desktop'


def installed_source_counts(items):
    result={'all':len(items),'system':0,'store':0,'desktop':0}
    for item in items:
        result[installed_source_kind(item)]+=1
    return result


def filter_installed_inventory(items, kind='all', term=''):
    if kind not in ('all','system','store','desktop'):
        raise ValueError('Geçersiz program kaynak filtresi')
    term=term.strip().casefold()
    return sorted((item for item in items
            if (kind=='all' or installed_source_kind(item)==kind)
            and (not term or term in display_installed_name(item).casefold() or any(term in str(item.get(k,'')).casefold()
                                 for k in ('name','publisher','version','source','category')))),key=installed_display_sort_key)


def registry_inventory_key(scope, subname, item):
    """Collapse only mirrored 32/64-bit registry views of the same uninstall record.

    Do not merge by display name: separate uninstallers and user scopes must stay
    independently selectable for safe removal.
    """
    return (
        'registry', scope, subname.casefold(),
        str(item.get('name', '')).casefold(),
        str(item.get('version', '')).casefold(),
        str(item.get('publisher', '')).casefold(),
        str(item.get('uninstall_string', '')).strip().casefold(),
    )


def installed_program_inventory():
    """Inventory of registry and Appx packages, with uninstall metadata (never executed)."""
    if sys.platform != 'win32':
        raise OSError('Yüklü program taraması Windows gerektirir')
    import winreg
    entries={}
    roots=((winreg.HKEY_LOCAL_MACHINE,'Tüm kullanıcılar'),
           (winreg.HKEY_CURRENT_USER,'Geçerli kullanıcı'))
    paths=(r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',
           r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall')
    def read(key,name):
        try:return str(winreg.QueryValueEx(key,name)[0]).strip()
        except (FileNotFoundError,OSError,ValueError,TypeError):return ''
    for root,scope in roots:
        for base in paths:
            try:parent=winreg.OpenKey(root,base)
            except OSError:continue
            with parent:
                idx=0
                while True:
                    try:subname=winreg.EnumKey(parent,idx);idx+=1
                    except OSError:break
                    try:sub=winreg.OpenKey(parent,subname)
                    except OSError:continue
                    with sub:
                        name=read(sub,'DisplayName')
                        if not name:continue
                        system=(read(sub,'SystemComponent')=='1' or
                                bool(read(sub,'ParentKeyName')) or
                                read(sub,'ReleaseType').casefold() in ('hotfix','security update','update rollup'))
                        item={'name':name,'version':read(sub,'DisplayVersion'),
                              'publisher':read(sub,'Publisher'),
                              'source':'Windows kayıtları · '+scope,'id':subname,
                              'display_icon':read(sub,'DisplayIcon'),
                              'uninstall_string':read(sub,'UninstallString'),
                              'system':system}
                        key=registry_inventory_key(scope,subname,item)
                        entries.setdefault(key,item)
    ps=shutil.which('powershell.exe') or shutil.which('powershell')
    if ps:
        # Start Menu names are user-facing; Get-AppxPackage.Name is a technical ID.
        # Match on PackageFamilyName, never on a guessed substring of the app name.
        command=(
            '[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false); '
            '$OutputEncoding=[Console]::OutputEncoding; '
            '$start=@{}; '
            'Get-StartApps | ForEach-Object { '
            '  $family=($_.AppID -split "!",2)[0]; '
            '  if ($family -and $_.Name -and $_.AppID.Contains("!")) { '
            '    if (-not $start.ContainsKey($family)) { $start[$family]=@() }; '
            '    $start[$family]+=[string]$_.Name '
            '  } '
            '}; '
            'Get-AppxPackage | ForEach-Object { '
            '  $pkg=$_; $names=@($start[$pkg.PackageFamilyName] | Select-Object -Unique); '
            '  $friendly=if ($names.Count -eq 1) { [string]$names[0] } else { \"\" }; '
            '  [pscustomobject]@{Name=$pkg.Name; Version=[string]$pkg.Version; '
            '    Publisher=$pkg.Publisher; PackageFullName=$pkg.PackageFullName; '
            '    PackageFamilyName=$pkg.PackageFamilyName; DisplayName=$friendly; '
            '    NonRemovable=$pkg.NonRemovable; IsFramework=$pkg.IsFramework; '
            '    IsResourcePackage=$pkg.IsResourcePackage} '
            '} | ConvertTo-Json -Compress -Depth 3'
        )
        try:
            result=subprocess.run([ps,'-NoProfile','-NonInteractive','-Command',command],
                                  capture_output=True,text=True,encoding='utf-8',errors='replace',
                                  timeout=35,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            if result.returncode==0 and result.stdout.strip():
                data=json.loads(result.stdout.lstrip('\ufeff'))
                if isinstance(data,dict):data=[data]
                for item in data if isinstance(data,list) else []:
                    name=str(item.get('Name','')).strip()
                    if not name:continue
                    ver=str(item.get('Version','')).strip()
                    publisher=str(item.get('Publisher','')).strip()
                    system=any(item.get(k) is True for k in ('NonRemovable','IsFramework','IsResourcePackage'))
                    entries.setdefault(('appx',str(item.get('PackageFullName') or name).casefold()),
                        {'name':name,'version':ver,'publisher':publisher,
                         'source':'Microsoft Store / Appx','id':name,'system':system,
                         'package_full_name':str(item.get('PackageFullName') or ''),
                         'display_name':str(item.get('DisplayName') or '')})
        except (OSError,ValueError,subprocess.TimeoutExpired):pass
    return sorted(entries.values(),key=installed_display_sort_key)


def uninstall_spec(item):
    """Return a strictly bounded OS uninstall command. Never use shell=True."""
    if installed_source_kind(item)=='system':
        raise ValueError('Sistem uygulamaları bu ekrandan kaldırılamaz.')
    if installed_source_kind(item)=='store':
        full=item.get('package_full_name','')
        if not full or not re.fullmatch(r'[A-Za-z0-9_.~+-]{5,300}',full):
            raise ValueError('Store paket kimliği doğrulanamadı.')
        return ['powershell.exe','-NoProfile','-NonInteractive','-Command',
                'Remove-AppxPackage -Package '+full]
    command=str(item.get('uninstall_string') or '').strip()
    if not command or len(command)>2048 or any(ch in command for ch in '\r\n\x00'):
        raise ValueError('Bu program için güvenli kaldırma komutu bulunamadı.')
    # Registry value is a command-line supplied by installed software. Do not launch
    # commands through cmd.exe, powershell, scripts, URLs or shell metacharacters.
    import shlex
    args=shlex.split(command,posix=False)
    if not args:raise ValueError('Kaldırma komutu boş.')
    executable=args[0].strip('"')
    if Path(executable).name.casefold() in ('cmd.exe','powershell.exe','pwsh.exe','wscript.exe','cscript.exe','mshta.exe','rundll32.exe'):
        raise ValueError('Bu kaldırıcı için Windows uygulama ayarlarını kullanın.')
    if Path(executable).name.casefold() in ('msiexec.exe','msiexec'):
        return args
    if not Path(os.path.expandvars(executable)).is_file() or not executable.casefold().endswith('.exe'):
        raise ValueError('Kaldırıcı dosyası doğrulanamadı.')
    return args

def list_installed_packages():
    if sys.platform!='win32':raise OSError('Winget yalnızca Windows üzerinde kullanılabilir')
    USER_DIR.mkdir(parents=True,exist_ok=True)
    p=subprocess.run(['winget','export','--output',str(USER_DIR/'temp-export.json'),'--accept-source-agreements'],capture_output=True,text=True,timeout=90,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    temp=USER_DIR/'temp-export.json'
    try:
        if p.returncode or not temp.exists():raise OSError(p.stderr or p.stdout or 'winget export başarısız')
        data=json.loads(temp.read_text(encoding='utf-8-sig'))
        return sorted({pkg['PackageIdentifier'] for source in data.get('Sources',[]) for pkg in source.get('Packages',[]) if PKG.fullmatch(pkg.get('PackageIdentifier',''))})
    finally:temp.unlink(missing_ok=True)

def select_safe_paths(path):
    p=path.resolve(strict=True)
    if not p.is_dir() or p.is_symlink():raise ValueError('Kaynak geçerli bir klasör olmalı')
    return p

def safe_backup(source, archive):
    source=select_safe_paths(source);archive=archive.resolve()
    if archive==source or source in archive.parents:raise ValueError('Yedek dosyası kaynak klasörün içinde olamaz')
    if archive.exists():raise ValueError('Hedef dosya mevcut, başka ad seç')
    files=[];total=0
    for root,dirs,names in os.walk(source,followlinks=False):
        here=Path(root);dirs[:]=[d for d in dirs if not (here/d).is_symlink()]
        for name in names:
            p=here/name
            if p.is_symlink() or not p.is_file():continue
            if p.resolve()==archive:continue
            size=p.stat().st_size;total+=size
            if len(files)>=MAX_FILES or total>MAX_BYTES:raise ValueError('Yedek sınırı aşıldı (10.000 dosya / 8 GiB)')
            files.append((p,p.relative_to(source).as_posix()))
    archive.parent.mkdir(parents=True,exist_ok=True)
    tmp=archive.with_name(archive.name+'.partial')
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=4,allowZip64=True) as z:
            for path,name in files:z.write(path,name)
        with zipfile.ZipFile(tmp) as z:
            if z.testzip() is not None:raise ValueError('Yedek doğrulanamadı')
        tmp.replace(archive)
    finally:tmp.unlink(missing_ok=True)
    return len(files)

def validate_raw_zip_filenames(archive, z):
    """Reject raw ZIP entry names that ZipInfo normalizes on Windows.

    Python's ZipInfo constructor normalizes backslashes on Windows; inspecting
    ZipInfo.filename alone can therefore miss unsafe original archive names.
    Read central directory file-name bytes directly, using zipfile's computed
    offset (which also accommodates self-extracting prefixes and ZIP64).
    """
    import struct
    with Path(archive).open('rb') as stream:
        stream.seek(z.start_dir)
        for entry in z.infolist():
            header=stream.read(46)
            if len(header)!=46 or header[:4]!=b'PK\x01\x02':
                raise ValueError('Geçersiz ZIP merkez dizini')
            name_len, extra_len, comment_len=struct.unpack_from('<HHH', header, 28)
            raw_name=stream.read(name_len)
            if len(raw_name)!=name_len:
                raise ValueError('Eksik ZIP dosya adı')
            if b'\\' in raw_name or b'\x00' in raw_name:
                raise ValueError('Güvensiz ham ZIP dosya yolu')
            stream.seek(extra_len+comment_len,1)
            # Local file header may carry a different name; reject that too.
            pos=stream.tell()
            stream.seek(entry.header_offset)
            local=stream.read(30)
            if len(local)!=30 or local[:4]!=b'PK\x03\x04':
                raise ValueError('Geçersiz ZIP yerel başlığı')
            local_len,local_extra=struct.unpack_from('<HH',local,26)
            local_name=stream.read(local_len)
            if len(local_name)!=local_len or local_name!=raw_name:
                raise ValueError('ZIP dosya adı uyuşmuyor')
            stream.seek(pos)


def inspect_backup(archive, target=None):
    """Read-only ZIP inspection. Validate every entry before allowing restoration."""
    archive=Path(archive)
    if not zipfile.is_zipfile(archive):raise ValueError('Geçersiz ZIP dosyası')
    files=[];seen=set();total=0
    root=Path(target).resolve() if target is not None else None
    with zipfile.ZipFile(archive) as z:
        validate_raw_zip_filenames(archive, z)
        entries=z.infolist()
        if len(entries)>MAX_FILES:raise ValueError('Arşivde çok fazla dosya var')
        for item in entries:
            name=item.filename
            # Windows-specific unsafe paths must also be rejected on non-Windows test platforms.
            relative=Path(name)
            parts=name.rstrip('/').split('/')
            if (not name or name.startswith(('/', '\\')) or '\\' in name or ':' in name
                or any(x in ('..','') for x in parts) or any(x.endswith(('.', ' ')) for x in parts)
                or any(x.upper().split('.')[0] in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))} for x in parts)):
                raise ValueError('Güvensiz dosya yolu: '+name)
            mode=(item.external_attr>>16)&0o170000
            if mode in (0o120000,0o060000,0o020000):raise ValueError('Bağlantı veya özel dosya desteklenmiyor')
            collision='/'.join(parts).casefold()
            if collision in seen:raise ValueError('Arşivde çakışan yollar')
            seen.add(collision)
            total+=item.file_size
            if total>MAX_BYTES:raise ValueError('Arşiv boyutu güvenlik sınırını aşıyor')
            if item.file_size>max(1024*1024,item.compress_size*500):
                raise ValueError('Olağandışı sıkıştırma oranı')
            if root:
                dest=(root/relative).resolve()
                if not dest.is_relative_to(root):raise ValueError('Dosya hedef dışına taşıyor')
                if not item.is_dir() and (dest.exists() or dest.is_symlink()):
                    raise ValueError('Mevcut dosyanın üzerine yazılmayacak: '+str(dest))
            if not item.is_dir():files.append({'path':name,'size':item.file_size})
    return {'count':len(files),'bytes':total,'files':files,'sha256':hash_file(archive)}

def hash_file(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for data in iter(lambda:f.read(1024*1024),b''):h.update(data)
    return h.hexdigest()

def restore_backup(archive,target):
    target=Path(target).resolve()
    archive=Path(archive).resolve()
    result=inspect_backup(archive,target)
    if target==archive.parent or target in archive.parents:
        raise ValueError('Geri yükleme klasörü yedek dosyasını içeremez')
    target.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for entry in result['files']:
            dest=target/entry['path']
            dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(entry['path']) as src,dest.open('xb') as dst:shutil.copyfileobj(src,dst)
    return result['count']

def list_backups(folder):
    """List ZIP files from a user-chosen folder (no recursive scanning)."""
    folder=Path(folder)
    if not folder.is_dir():return []
    return sorted((p for p in folder.glob('*.zip') if p.is_file() and not p.is_symlink()),key=lambda p:p.stat().st_mtime,reverse=True)

def system_report():
    return {'date':datetime.now().astimezone().isoformat(),'system':platform.system(),'release':platform.release(),'version':platform.version(),'machine':platform.machine(),'processor':platform.processor(),'python':platform.python_version(),'disks':[{'path':str(p),'total':shutil.disk_usage(p).total,'free':shutil.disk_usage(p).free} for p in ([Path(os.getenv('SystemDrive','C:')+'/')] if sys.platform=='win32' else [Path.home()])]}

def driver_inventory():
    if sys.platform!='win32':raise OSError('Yalnızca Windows')
    p=subprocess.run(['pnputil','/enum-drivers'],capture_output=True,timeout=90,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    output=decode_windows_tool_output(p.stdout)
    errors=decode_windows_tool_output(p.stderr)
    if p.returncode:raise OSError(errors.strip() or output.strip() or f'PnPUtil hata kodu {p.returncode}')
    if not output.strip():raise OSError('PnPUtil sürücü paketleri için boş çıktı verdi.')
    return output

def parse_pnp_devices(text):
    """Parse key/value PnPUtil blocks without depending on localized labels for every field."""
    import re
    devices=[]
    for block in re.split(r'\n\s*\n', text.replace('\r','\n')):
        entry={}
        for line in block.splitlines():
            if ':' not in line: continue
            key,value=line.split(':',1)
            k=key.strip().casefold(); v=value.strip()
            if not v: continue
            if k in ('instance id','örnek kimliği','aygıt örneği kimliği','device instance id'): entry['instance_id']=v
            elif k in ('device description','aygıt açıklaması','aygıt tanımı'): entry['name']=v
            elif k in ('class name','sınıf adı'): entry['class_name']=v
            elif k in ('manufacturer name','üretici adı'): entry['manufacturer']=v
            elif k in ('status','durum'): entry['status']=v
            elif k in ('problem code','sorun kodu','problem'): entry['problem']=v
            elif k in ('driver name','sürücü adı'): entry['driver']=v
            elif k in ('hardware ids','donanım kimlikleri','hardware id'): entry['hardware_ids']=v
            elif k in ('driver version','sürücü sürümü'): entry['driver_version']=v
            elif k in ('driver date','sürücü tarihi'): entry['driver_date']=v
            else: entry.setdefault('other',[]).append(f'{key.strip()}: {v}')
        if entry.get('instance_id'):
            entry.setdefault('name',entry['instance_id'])
            devices.append(entry)
    return devices

def decode_windows_tool_output(raw):
    """Decode native Windows command output without introducing replacement characters.

    PnPUtil typically writes using the active OEM console code page on Windows;
    UTF-8 is accepted first when it is genuinely UTF-8.
    """
    if isinstance(raw,str):return raw
    if not isinstance(raw,bytes):return str(raw)
    try:return raw.decode('utf-8-sig')
    except UnicodeDecodeError:pass
    if sys.platform=='win32':
        try:
            import ctypes
            codepage=ctypes.windll.kernel32.GetOEMCP()
            if codepage:return raw.decode(f'cp{codepage}')
        except (OSError,LookupError,UnicodeDecodeError,AttributeError):pass
    for encoding in ('cp857','cp1254','cp850'):
        try:return raw.decode(encoding)
        except (UnicodeDecodeError,LookupError):continue
    return raw.decode('utf-8',errors='replace')

# Windows PnP setup classes; names shown to users, not guesses based on vendors.
DEVICE_CLASS_LABELS = {
    'display':'Ekran / görüntü', 'monitor':'Monitör', 'media':'Ses ve medya',
    'audioendpoint':'Ses çıkış / giriş', 'sound':'Ses', 'net':'Ağ / internet',
    'netclient':'Ağ bileşeni', 'netservice':'Ağ hizmeti', 'nettrans':'Ağ iletişimi',
    'bluetooth':'Bluetooth', 'usb':'USB', 'usbdevice':'USB aygıtı',
    'keyboard':'Klavye', 'mouse':'Fare / işaretçi', 'hidclass':'İnsan arayüzü (HID)',
    'diskdrive':'Disk / depolama', 'hdc':'Depolama denetleyicisi',
    'scsiadapter':'Depolama denetleyicisi', 'volume':'Disk birimi',
    'volumesnapshot':'Disk gölge kopyası', 'storagevolumes':'Depolama birimi',
    'system':'Sistem / anakart', 'computer':'Bilgisayar', 'processor':'İşlemci',
    'battery':'Pil / güç', 'firmware':'Ürün yazılımı (Firmware)',
    'softwarecomponent':'Yazılım bileşeni', 'softwaredevice':'Yazılım aygıtı',
    'biometric':'Biyometrik', 'camera':'Kamera', 'image':'Görüntüleme / tarayıcı',
    'printer':'Yazıcı', 'printqueue':'Yazdırma kuyruğu', 'ports':'Bağlantı noktası (COM/LPT)',
    'modem':'Modem', 'securitydevices':'Güvenlik aygıtı', 'smartcardreader':'Akıllı kart okuyucu',
    'sensor':'Sensör', 'extension':'Sürücü uzantısı', 'base':'Sistem aygıtı',
}

def device_type_label(device):
    """Describe the reported PnP device class; do not invent a specific device."""
    cls=str(device.get('class_name') or '').strip()
    known=DEVICE_CLASS_LABELS.get(cls.casefold())
    if known:return known
    # Some Windows builds omit Class Name for ACPI devices. Keep the inference explicit.
    instance=str(device.get('instance_id') or '').upper()
    if not cls and instance.startswith('ACPI\\'):
        return 'Sistem / ACPI (tahmini)'
    if not cls and instance.startswith('ROOT\\'):
        return 'Sistem / sanal aygıt (tahmini)'
    return f'Diğer ({cls})' if cls else 'Türü bilinmiyor'

def display_device_name(device):
    """Show a descriptive label for Windows' synthetic root node, not a fake device."""
    name=str(device.get('name') or '').strip()
    instance=str(device.get('instance_id') or '').upper()
    if instance == 'HTREE\\ROOT\\0' and (not name or name.upper() == instance):
        return 'Windows donanım ağacı (kök düğüm)'
    return name or str(device.get('instance_id') or '')


def enrich_devices_from_powershell(devices):
    """Use Windows PnP friendly names when PnPUtil provides only device IDs.

    The raw instance ID remains authoritative for matching and driver operations.
    Failure to query PowerShell must not erase PnPUtil results.
    """
    ps=shutil.which('powershell.exe') or shutil.which('powershell')
    if not ps or not devices:
        return devices
    command=(
        '[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false); '
        '$OutputEncoding=[Console]::OutputEncoding; '
        'Get-PnpDevice | ForEach-Object { $d=$_; '
        '$m=Get-PnpDeviceProperty -InstanceId $d.InstanceId -KeyName DEVPKEY_Device_Manufacturer -ErrorAction SilentlyContinue; '
        '[pscustomobject]@{InstanceId=$d.InstanceId;FriendlyName=$d.FriendlyName;Class=$d.Class;Status=$d.Status; '
        'Manufacturer=if($m){[string]$m.Data}else{\"\"}} } | '
        'ConvertTo-Json -Compress -Depth 3'
    )
    try:
        p=subprocess.run([ps,'-NoProfile','-NonInteractive','-Command',command],
                         capture_output=True,timeout=60,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        if p.returncode:
            return devices
        payload=json.loads(p.stdout.decode('utf-8-sig'))
        if isinstance(payload,dict):
            payload=[payload]
        if not isinstance(payload,list):
            return devices
        by_id={str(x.get('InstanceId') or '').casefold():x for x in payload if isinstance(x,dict)}
        for device in devices:
            match=by_id.get(str(device.get('instance_id') or '').casefold())
            if not match:
                continue
            friendly=str(match.get('FriendlyName') or '').strip()
            if friendly and (not device.get('name') or device.get('name')==device.get('instance_id')):
                device['name']=friendly
            if not device.get('manufacturer') and match.get('Manufacturer'):
                device['manufacturer']=str(match['Manufacturer']).strip()
            if not device.get('class_name') and match.get('Class'):
                device['class_name']=str(match['Class'])
            if not device.get('status') and match.get('Status'):
                device['status']=str(match['Status'])
    except (OSError,ValueError,UnicodeError,subprocess.TimeoutExpired):
        pass
    return devices


def device_inventory():
    """Read-only PnP device inventory; never downloads or installs a driver."""
    if sys.platform!='win32':raise OSError('Aygıt taraması yalnızca Windows üzerinde çalışır.')
    flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
    commands=[['pnputil','/enum-devices','/connected','/deviceids'], ['pnputil','/enum-devices','/problem','/deviceids']]
    result=[]
    for argv in commands:
        p=subprocess.run(argv,capture_output=True,timeout=90,creationflags=flags)
        if p.returncode:
            raise OSError(decode_windows_tool_output(p.stderr or p.stdout or f'PnPUtil hata kodu: {p.returncode}')[-1500:])
        result.append(decode_windows_tool_output(p.stdout))
    all_devices=parse_pnp_devices(result[0]); problems=parse_pnp_devices(result[1]); by_id={d['instance_id'].casefold():d for d in all_devices}
    for d in problems:
        key=d['instance_id'].casefold()
        if key in by_id:
            by_id[key]['problem']=d.get('problem','Sorun bildirildi')
        else:
            d['problem']=d.get('problem','Sorun bildirildi');by_id[key]=d
    devices=enrich_devices_from_powershell(list(by_id.values()))
    return sorted(devices,key=lambda d:(not bool(d.get('problem')),d.get('name','').casefold()))

def export_drivers(dest):
    if sys.platform!='win32':raise OSError('Yalnızca Windows')
    dest=dest.resolve();dest.mkdir(parents=True,exist_ok=True)
    p=subprocess.run(['pnputil','/export-driver','*',str(dest)],capture_output=True,text=True,errors='replace',timeout=600,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if p.returncode:raise OSError(p.stderr or p.stdout or f'PnPUtil hata kodu {p.returncode}')
    return p.stdout

def save_event(typ,status,detail):
    USER_DIR.mkdir(parents=True,exist_ok=True)
    with (USER_DIR/'events.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'date':datetime.now().astimezone().isoformat(),'type':typ,'status':status,'detail':detail},ensure_ascii=False)+'\n')

def load_events():
    out=[]
    for name in ('events.jsonl','install-history.jsonl'):
        p=USER_DIR/name
        if not p.exists():continue
        for line in p.read_text(encoding='utf-8',errors='replace').splitlines()[-300:]:
            try:
                x=json.loads(line)
                if name.startswith('install'):x={'date':x.get('date'),'type':x.get('type'),'detail':', '.join(x.get('packages',[])),'status':f"{x.get('success',0)} başarılı / {x.get('failure',0)} başarısız"}
                out.append(x)
            except (ValueError,TypeError):pass
    return sorted(out,key=lambda x:x.get('date',''),reverse=True)[:300]
