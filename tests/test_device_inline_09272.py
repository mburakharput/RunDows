from pathlib import Path
import ast
from unittest.mock import patch
from rundows import services
ROOT=Path(__file__).resolve().parents[1]

def test_device_view_embedded():
    s=(ROOT/'main.py').read_text(encoding='utf-8')
    module=ast.parse(s)
    main=next(n for n in module.body if isinstance(n,ast.ClassDef) and n.name=='Main')
    scan=next(n for n in main.body if isinstance(n,ast.FunctionDef) and n.name=='scan_devices')
    assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='QDialog' for n in ast.walk(scan))
    assert 'self.device_table' in s and 'def render_devices(self,*_)' in s
    assert 'Donanımı tara / yenile' in s

def test_turkish_pnp_codepage():
    with patch.object(services.sys,'platform','win32'):
        # cp857 is used on many Turkish Windows OEM consoles.
        raw='Aygıt Açıklaması: ACPI Açma/Kapama Düğmesi'.encode('cp857')
        decoded=services.decode_windows_tool_output(raw)
    assert 'Açma/Kapama' in decoded and 'Düğmesi' in decoded

def test_utf8_pnp_output():
    assert services.decode_windows_tool_output('Sürücü: Çalışıyor'.encode('utf-8'))=='Sürücü: Çalışıyor'
