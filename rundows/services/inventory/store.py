"""Store/Appx and shared installed-program presentation helpers."""

import re
import unicodedata

FRIENDLY_APPX_NAMES = {
    '5319275a.whatsappdesktop': 'WhatsApp',
    'appup.intelgraphicsexperience': 'Intel Graphics Experience',
    'clipchamp.clipchamp': 'Clipchamp',
    'creativetechnologyltd.soundblasterconnect': 'Sound Blaster Connect',
    'microsoft.microsoftofficehub': 'Microsoft 365',
    'microsoft.windowscalculator': 'Hesap Makinesi',
    'microsoft.windowsnotepad': 'Not Defteri',
    'microsoft.windowsterminal': 'Windows Terminal',
    'microsoft.microsoftstickynotes'.casefold(): 'Yapışkan Notlar',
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
    raw = str(item.get('publisher') or '').strip()
    if re.fullmatch(r'[0-9a-fA-F]{8}-[0-9a-fA-F-]{27,}', raw):
        return 'Yayıncı bilgisi belirtilmemiş'
    if not raw.startswith(('CN=', 'cn=')):
        return raw
    match = re.search(r'(?:^|,)\s*O=([^,]+)', raw, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    match = re.match(r'CN=([^,]+)', raw, re.IGNORECASE)
    return match.group(1).strip() if match else raw


def protected_appx(item):
    """Conservatively protect clearly internal Windows Appx records."""
    if not str(item.get('source', '')).startswith('Microsoft Store / Appx'):
        return False
    name = str(item.get('name') or '').casefold()
    return name.startswith(('microsoft.windows.', 'microsoft.net.native.',
                            'microsoft.vclibs.', 'microsoft.ui.xaml.',
                            'microsoft.aad.', 'microsoft.accountscontrol',
                            'microsoft.bioenrollment', 'microsoft.cred',
                            'microsoft.desktopappinstaller'))


def readable_system_package_name(name):
    """Format known Microsoft component IDs without claiming an unverified app title."""
    value = str(name or '').strip()
    lower = value.casefold()
    prefixes = ('microsoft.windows.', 'microsoft.')
    prefix = next((x for x in prefixes if lower.startswith(x)), None)
    if prefix is None:
        return value
    component = value[len(prefix):]
    if not component or not re.fullmatch(r'[A-Za-z0-9._-]{3,120}', component):
        return value
    formatted = re.sub(r'(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])', ' ', component.replace('.', ' · '))
    return ('Windows bileşeni · ' if prefix == 'microsoft.windows.' else 'Microsoft bileşeni · ') + formatted


def display_installed_name(item):
    """A display-only Appx alias; never replace package identity used for removal."""
    original = str(item.get('name') or '').strip()
    if not str(item.get('source', '')).startswith('Microsoft Store / Appx'):
        return original
    return (str(item.get('display_name') or '').strip()
            or FRIENDLY_APPX_NAMES.get(original.casefold())
            or readable_system_package_name(original))


def installed_display_sort_key(item):
    """Sort by the name shown to users, with Turkish letters grouped naturally."""
    value = display_installed_name(item).strip()
    unidentified = bool(re.fullmatch(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}', value))
    order = {'ç': 'c~', 'ğ': 'g~', 'ı': 'i', 'i': 'i~', 'ö': 'o~', 'ş': 's~', 'ü': 'u~'}
    folded = ''.join(order.get(c, c) for c in value.lower())
    folded = unicodedata.normalize('NFKD', folded)
    folded = ''.join(c for c in folded if not unicodedata.combining(c))
    return (1 if unidentified else 0, folded, value.casefold(),
            str(item.get('package_full_name') or item.get('id') or '').casefold())


def possible_duplicate_names(items):
    """Flag similar installed names, but never merge or delete install records."""
    groups = {}
    for item in items:
        if str(item.get('source', '')).startswith('Microsoft Store / Appx'):
            continue
        name = display_installed_name(item).casefold().replace(' ', '')
        if name:
            groups.setdefault(name, []).append(item)
    return {name for name, group in groups.items() if len(group) > 1}


def installed_source_kind(item):
    """A conservative inventory category, not proof of original download channel."""
    if item.get('system') or protected_appx(item):
        return 'system'
    if str(item.get('source', '')).startswith('Microsoft Store / Appx'):
        return 'store'
    return 'desktop'


def installed_source_counts(items):
    result = {'all': len(items), 'system': 0, 'store': 0, 'desktop': 0}
    for item in items:
        result[installed_source_kind(item)] += 1
    return result


def filter_installed_inventory(items, kind='all', term=''):
    if kind not in ('all', 'system', 'store', 'desktop'):
        raise ValueError('Geçersiz program kaynak filtresi')
    term = term.strip().casefold()
    return sorted((item for item in items
            if (kind == 'all' or installed_source_kind(item) == kind)
            and (not term or term in display_installed_name(item).casefold() or any(term in str(item.get(k, '')).casefold()
                                 for k in ('name', 'publisher', 'version', 'source', 'category')))),
        key=installed_display_sort_key)
