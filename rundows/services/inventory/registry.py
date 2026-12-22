"""Installed-program inventory read from the Windows registry uninstall keys."""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

from rundows.services.inventory.store import installed_display_sort_key, installed_source_kind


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
    import winreg
    if sys.platform != 'win32':
        raise OSError('Yüklü program taraması Windows gerektirir')
    entries = {}
    roots = ((winreg.HKEY_LOCAL_MACHINE, 'Tüm kullanıcılar'),
             (winreg.HKEY_CURRENT_USER, 'Geçerli kullanıcı'))
    paths = (r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',
             r'SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall')

    def read(key, name):
        try:
            return str(winreg.QueryValueEx(key, name)[0]).strip()
        except (FileNotFoundError, OSError, ValueError, TypeError):
            return ''

    for root, scope in roots:
        for base in paths:
            try:
                parent = winreg.OpenKey(root, base)
            except OSError:
                continue
            with parent:
                idx = 0
                while True:
                    try:
                        subname = winreg.EnumKey(parent, idx)
                        idx += 1
                    except OSError:
                        break
                    try:
                        sub = winreg.OpenKey(parent, subname)
                    except OSError:
                        continue
                    with sub:
                        name = read(sub, 'DisplayName')
                        if not name:
                            continue
                        system = (read(sub, 'SystemComponent') == '1' or
                                  bool(read(sub, 'ParentKeyName')) or
                                  read(sub, 'ReleaseType').casefold() in ('hotfix', 'security update', 'update rollup'))
                        item = {'name': name, 'version': read(sub, 'DisplayVersion'),
                                'publisher': read(sub, 'Publisher'),
                                'source': 'Windows kayıtları · ' + scope, 'id': subname,
                                'display_icon': read(sub, 'DisplayIcon'),
                                'uninstall_string': read(sub, 'UninstallString'),
                                'system': system}
                        key = registry_inventory_key(scope, subname, item)
                        entries.setdefault(key, item)
    ps = shutil.which('powershell.exe') or shutil.which('powershell')
    if ps:
        command = (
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
            '  $friendly=if ($names.Count -eq 1) { [string]$names[0] } else { "" }; '
            '  [pscustomobject]@{Name=$pkg.Name; Version=[string]$pkg.Version; '
            '    Publisher=$pkg.Publisher; PackageFullName=$pkg.PackageFullName; '
            '    PackageFamilyName=$pkg.PackageFamilyName; DisplayName=$friendly; '
            '    NonRemovable=$pkg.NonRemovable; IsFramework=$pkg.IsFramework; '
            '    IsResourcePackage=$pkg.IsResourcePackage} '
            '} | ConvertTo-Json -Compress -Depth 3'
        )
        try:
            result = subprocess.run([ps, '-NoProfile', '-NonInteractive', '-Command', command],
                                    capture_output=True, text=True, encoding='utf-8', errors='replace',
                                    timeout=35, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if result.returncode == 0 and result.stdout.strip():
                data = json.loads(result.stdout.lstrip('\ufeff'))
                if isinstance(data, dict):
                    data = [data]
                for item in data if isinstance(data, list) else []:
                    name = str(item.get('Name', '')).strip()
                    if not name:
                        continue
                    ver = str(item.get('Version', '')).strip()
                    publisher = str(item.get('Publisher', '')).strip()
                    system = any(item.get(k) is True for k in ('NonRemovable', 'IsFramework', 'IsResourcePackage'))
                    entries.setdefault(('appx', str(item.get('PackageFullName') or name).casefold()),
                                       {'name': name, 'version': ver, 'publisher': publisher,
                                        'source': 'Microsoft Store / Appx', 'id': name, 'system': system,
                                        'package_full_name': str(item.get('PackageFullName') or ''),
                                        'display_name': str(item.get('DisplayName') or '')})
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
    return sorted(entries.values(), key=installed_display_sort_key)


def uninstall_spec(item):
    """Return a strictly bounded OS uninstall command. Never use shell=True."""
    if installed_source_kind(item) == 'system':
        raise ValueError('Sistem uygulamaları bu ekrandan kaldırılamaz.')
    if installed_source_kind(item) == 'store':
        full = item.get('package_full_name', '')
        if not full or not re.fullmatch(r'[A-Za-z0-9_.~+-]{5,300}', full):
            raise ValueError('Store paket kimliği doğrulanamadı.')
        return ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
                'Remove-AppxPackage -Package ' + full]
    command = str(item.get('uninstall_string') or '').strip()
    if not command or len(command) > 2048 or any(ch in command for ch in '\r\n\x00'):
        raise ValueError('Bu program için güvenli kaldırma komutu bulunamadı.')
    args = shlex.split(command, posix=False)
    if not args:
        raise ValueError('Kaldırma komutu boş.')
    executable = args[0].strip('"')
    if Path(executable).name.casefold() in ('cmd.exe', 'powershell.exe', 'pwsh.exe', 'wscript.exe', 'cscript.exe', 'mshta.exe', 'rundll32.exe'):
        raise ValueError('Bu kaldırıcı için Windows uygulama ayarlarını kullanın.')
    if Path(executable).name.casefold() in ('msiexec.exe', 'msiexec'):
        return args
    if not Path(os.path.expandvars(executable)).is_file() or not executable.casefold().endswith('.exe'):
        raise ValueError('Kaldırıcı dosyası doğrulanamadı.')
    return args
