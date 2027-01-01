"""Safe, reversible per-user (HKCU) Windows post-install tweaks.

Inspired by Chris Titus Tech WinUtil, strictly limited to low-risk HKCU
Explorer/taskbar preferences that never require admin elevation or break
Windows Update / security features.
"""
from __future__ import annotations

import sys

EXPLORER_ADV = r'SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\Advanced'
SEARCH_KEY = r'SOFTWARE\Microsoft\Windows\CurrentVersion\Search'
CLASSIC_MENU_KEY = r'SOFTWARE\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32'

SAFE_TWEAKS: list[dict] = [
    {
        'id': 'show_file_ext',
        'name': 'Dosya uzantılarını göster',
        'description': 'Dosya Gezgini’nde .exe, .zip, .json gibi tüm dosya uzantılarını görünür yapar (güvenlik önerisi).',
        'key': EXPLORER_ADV,
        'value_name': 'HideFileExt',
        'enabled_value': 0,
        'default_value': 1,
        'kind': 'dword',
    },
    {
        'id': 'show_hidden_files',
        'name': 'Gizli dosya ve klasörleri göster',
        'description': 'AppData gibi gizli klasörleri Dosya Gezgini’nde görünür yapar.',
        'key': EXPLORER_ADV,
        'value_name': 'Hidden',
        'enabled_value': 1,
        'default_value': 2,
        'kind': 'dword',
    },
    {
        'id': 'hide_taskbar_search',
        'name': 'Görev çubuğu arama kutusunu gizle',
        'description': 'Görev çubuğunda daha fazla alan açmak için arama kutusunu gizler.',
        'key': SEARCH_KEY,
        'value_name': 'SearchboxTaskbarMode',
        'enabled_value': 0,
        'default_value': 2,
        'kind': 'dword',
    },
    {
        'id': 'hide_taskbar_widgets',
        'name': 'Görev çubuğu Pencere Öğeleri (Widgets) düğmesini gizle',
        'description': 'Görev çubuğundaki hava durumu/haberler düğmesini kaldırır.',
        'key': EXPLORER_ADV,
        'value_name': 'TaskbarDa',
        'enabled_value': 0,
        'default_value': 1,
        'kind': 'dword',
    },
    {
        'id': 'classic_context_menu',
        'name': 'Windows 11 klasik sağ tık menüsü',
        'description': 'Tüm seçenekleri tek tıkta görmek için Windows 10 tarzı sağ tık menüsünü etkinleştirir (Gezgin yeniden başlatılınca uygulanır).',
        'key': CLASSIC_MENU_KEY,
        'value_name': '',
        'enabled_value': '',
        'default_value': None,
        'kind': 'key_presence',
    },
]


def _find_tweak(tweak_id: str) -> dict:
    for item in SAFE_TWEAKS:
        if item['id'] == tweak_id:
            return item
    raise ValueError(f'Bilinmeyen ayar kimliği: {tweak_id}')


def get_tweak_status(tweak_id: str) -> bool | None:
    """Return True if enabled, False if default/disabled, or None outside Windows."""
    tweak = _find_tweak(tweak_id)
    if sys.platform != 'win32':
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, tweak['key']) as key:
            if tweak['kind'] == 'key_presence':
                return True
            value, _ = winreg.QueryValueEx(key, tweak['value_name'])
            return value == tweak['enabled_value']
    except FileNotFoundError:
        return False
    except OSError:
        return None


def set_tweak(tweak_id: str, enabled: bool) -> bool:
    """Apply or revert one reversible HKCU tweak. Returns True on success."""
    tweak = _find_tweak(tweak_id)
    if sys.platform != 'win32':
        raise OSError('Bu ayar yalnızca Windows üzerinde değiştirilebilir.')
    import winreg
    if tweak['kind'] == 'key_presence':
        if enabled:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, tweak['key']) as key:
                winreg.SetValueEx(key, '', 0, winreg.REG_SZ, '')
        else:
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, tweak['key'])
            except FileNotFoundError:
                pass
            parent = tweak['key'].rsplit('\\', 1)[0]
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, parent)
            except OSError:
                pass
        return True

    target_value = tweak['enabled_value'] if enabled else tweak['default_value']
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, tweak['key']) as key:
        winreg.SetValueEx(key, tweak['value_name'], 0, winreg.REG_DWORD, int(target_value))
    return True
