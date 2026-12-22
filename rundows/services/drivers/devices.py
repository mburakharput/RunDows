"""Read-only Windows device and installed-driver inventory."""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEVICE_CLASS_LABELS = {
    'display': 'Ekran / görüntü', 'monitor': 'Monitör', 'media': 'Ses ve medya',
    'audioendpoint': 'Ses çıkış / giriş', 'sound': 'Ses', 'net': 'Ağ / internet',
    'netclient': 'Ağ bileşeni', 'netservice': 'Ağ hizmeti', 'nettrans': 'Ağ iletişimi',
    'bluetooth': 'Bluetooth', 'usb': 'USB', 'usbdevice': 'USB aygıtı',
    'keyboard': 'Klavye', 'mouse': 'Fare / işaretçi', 'hidclass': 'İnsan arayüzü (HID)',
    'diskdrive': 'Disk / depolama', 'hdc': 'Depolama denetleyicisi',
    'scsiadapter': 'Depolama denetleyicisi', 'volume': 'Disk birimi',
    'volumesnapshot': 'Disk gölge kopyası', 'storagevolumes': 'Depolama birimi',
    'system': 'Sistem / anakart', 'computer': 'Bilgisayar', 'processor': 'İşlemci',
    'battery': 'Pil / güç', 'firmware': 'Ürün yazılımı (Firmware)',
    'softwarecomponent': 'Yazılım bileşeni', 'softwaredevice': 'Yazılım aygıtı',
    'biometric': 'Biyometrik', 'camera': 'Kamera', 'image': 'Görüntüleme / tarayıcı',
    'printer': 'Yazıcı', 'printqueue': 'Yazdırma kuyruğu', 'ports': 'Bağlantı noktası (COM/LPT)',
    'modem': 'Modem', 'securitydevices': 'Güvenlik aygıtı', 'smartcardreader': 'Akıllı kart okuyucu',
    'sensor': 'Sensör', 'extension': 'Sürücü uzantısı', 'base': 'Sistem aygıtı',
}


def device_type_label(device):
    """Describe the reported PnP device class; do not invent a specific device."""
    cls = str(device.get('class_name') or '').strip()
    known = DEVICE_CLASS_LABELS.get(cls.casefold())
    if known:
        return known
    instance = str(device.get('instance_id') or '').upper()
    if not cls and instance.startswith('ACPI\\'):
        return 'Sistem / ACPI (tahmini)'
    if not cls and instance.startswith('ROOT\\'):
        return 'Sistem / sanal aygıt (tahmini)'
    return f'Diğer ({cls})' if cls else 'Türü bilinmiyor'


def display_device_name(device):
    """Show a descriptive label for Windows' synthetic root node, not a fake device."""
    name = str(device.get('name') or '').strip()
    instance = str(device.get('instance_id') or '').upper()
    if instance == 'HTREE\\ROOT\\0' and (not name or name.upper() == instance):
        return 'Windows donanım ağacı (kök düğüm)'
    return name or str(device.get('instance_id') or '')


def parse_pnp_devices(text):
    """Parse key/value PnPUtil blocks without depending on localized labels for every field."""
    devices = []
    for block in re.split(r'\n\s*\n', text.replace('\r', '\n')):
        entry = {}
        for line in block.splitlines():
            if ':' not in line:
                continue
            key, value = line.split(':', 1)
            k = key.strip().casefold(); v = value.strip()
            if not v:
                continue
            if k in ('instance id', 'örnek kimliği', 'aygıt örneği kimliği', 'device instance id'):
                entry['instance_id'] = v
            elif k in ('device description', 'aygıt açıklaması', 'aygıt tanımı'):
                entry['name'] = v
            elif k in ('class name', 'sınıf adı'):
                entry['class_name'] = v
            elif k in ('manufacturer name', 'üretici adı'):
                entry['manufacturer'] = v
            elif k in ('status', 'durum'):
                entry['status'] = v
            elif k in ('problem code', 'sorun kodu', 'problem'):
                entry['problem'] = v
            elif k in ('driver name', 'sürücü adı'):
                entry['driver'] = v
            elif k in ('hardware ids', 'donanım kimlikleri', 'hardware id'):
                entry['hardware_ids'] = v
            elif k in ('driver version', 'sürücü sürümü'):
                entry['driver_version'] = v
            elif k in ('driver date', 'sürücü tarihi'):
                entry['driver_date'] = v
            else:
                entry.setdefault('other', []).append(f'{key.strip()}: {v}')
        if entry.get('instance_id'):
            entry.setdefault('name', entry['instance_id'])
            devices.append(entry)
    return devices


def decode_windows_tool_output(raw):
    """Decode native Windows command output without introducing replacement characters."""
    if isinstance(raw, str):
        return raw
    if not isinstance(raw, bytes):
        return str(raw)
    try:
        return raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        pass
    if sys.platform == 'win32':
        try:
            import ctypes
            codepage = ctypes.windll.kernel32.GetOEMCP()
            if codepage:
                return raw.decode(f'cp{codepage}')
        except (OSError, LookupError, UnicodeDecodeError, AttributeError):
            pass
    for encoding in ('cp857', 'cp1254', 'cp850'):
        try:
            return raw.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return raw.decode('utf-8', errors='replace')


def enrich_devices_from_powershell(devices):
    """Use Windows PnP friendly names when PnPUtil provides only device IDs."""
    ps = shutil.which('powershell.exe') or shutil.which('powershell')
    if not ps or not devices:
        return devices
    command = (
        '[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false); '
        '$OutputEncoding=[Console]::OutputEncoding; '
        'Get-PnpDevice | Select-Object InstanceId,FriendlyName,Class,Status | '
        'ConvertTo-Json -Compress -Depth 3'
    )
    try:
        p = subprocess.run([ps, '-NoProfile', '-NonInteractive', '-Command', command],
                           capture_output=True, timeout=60,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if p.returncode:
            return devices
        payload = json.loads(p.stdout.decode('utf-8-sig'))
        if isinstance(payload, dict):
            payload = [payload]
        if not isinstance(payload, list):
            return devices
        by_id = {str(x.get('InstanceId') or '').casefold(): x for x in payload if isinstance(x, dict)}
        for device in devices:
            match = by_id.get(str(device.get('instance_id') or '').casefold())
            if not match:
                continue
            friendly = str(match.get('FriendlyName') or '').strip()
            if friendly and (not device.get('name') or device.get('name') == device.get('instance_id')):
                device['name'] = friendly
            if not device.get('manufacturer') and match.get('Manufacturer'):
                device['manufacturer'] = str(match['Manufacturer']).strip()
            if not device.get('class_name') and match.get('Class'):
                device['class_name'] = str(match['Class'])
            if not device.get('status') and match.get('Status'):
                device['status'] = str(match['Status'])
    except (OSError, ValueError, UnicodeError, subprocess.TimeoutExpired):
        pass
    return devices


def device_inventory():
    """Read-only PnP device inventory; never downloads or installs a driver."""
    if sys.platform != 'win32':
        raise OSError('Aygıt taraması yalnızca Windows üzerinde çalışır.')
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    commands = [['pnputil', '/enum-devices', '/connected', '/deviceids'],
                ['pnputil', '/enum-devices', '/problem', '/deviceids']]
    result = []
    for argv in commands:
        p = subprocess.run(argv, capture_output=True, timeout=90, creationflags=flags)
        if p.returncode:
            raise OSError(decode_windows_tool_output(p.stderr or p.stdout or f'PnPUtil hata kodu: {p.returncode}')[-1500:])
        result.append(decode_windows_tool_output(p.stdout))
    all_devices = parse_pnp_devices(result[0])
    problems = parse_pnp_devices(result[1])
    by_id = {d['instance_id'].casefold(): d for d in all_devices}
    for d in problems:
        key = d['instance_id'].casefold()
        if key in by_id:
            by_id[key]['problem'] = d.get('problem', 'Sorun bildirildi')
        else:
            d['problem'] = d.get('problem', 'Sorun bildirildi')
            by_id[key] = d
    devices = enrich_devices_from_powershell(list(by_id.values()))
    return sorted(devices, key=lambda d: (not bool(d.get('problem')), d.get('name', '').casefold()))


def driver_inventory():
    if sys.platform != 'win32':
        raise OSError('Yalnızca Windows')
    p = subprocess.run(['pnputil', '/enum-drivers'], capture_output=True, timeout=90,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    output = decode_windows_tool_output(p.stdout)
    errors = decode_windows_tool_output(p.stderr)
    if p.returncode:
        raise OSError(errors.strip() or output.strip() or f'PnPUtil hata kodu {p.returncode}')
    if not output.strip():
        raise OSError('PnPUtil sürücü paketleri için boş çıktı verdi.')
    return output


def export_drivers(dest):
    if sys.platform != 'win32':
        raise OSError('Yalnızca Windows')
    dest = dest.resolve(); dest.mkdir(parents=True, exist_ok=True)
    p = subprocess.run(['pnputil', '/export-driver', '*', str(dest)],
                       capture_output=True, text=True, errors='replace', timeout=600,
                       creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if p.returncode:
        raise OSError(p.stderr or p.stdout or f'PnPUtil hata kodu {p.returncode}')
    return p.stdout
