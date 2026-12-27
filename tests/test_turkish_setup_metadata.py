"""Check Turkish installer UI and publisher resource metadata."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ISS=(ROOT/'installer'/'rundows.iss').read_text(encoding='utf-8')
BUILD=(ROOT/'build-windows.ps1').read_text(encoding='utf-8')

def test_turkish_is_only_installer_language():
    assert '[Languages]' in ISS
    section=ISS.split('[Languages]',1)[1].split('[Files]',1)[0]
    assert 'Name: "turkish"; MessagesFile: "compiler:Languages\\Turkish.isl"' in section
    assert 'Name: "english"' not in section

def test_setup_icon_and_publisher_metadata():
    for entry in ('SetupIconFile=..\\build\\rundows.ico',
                  'AppPublisher=mburakharput','VersionInfoCompany=mburakharput',
                  'VersionInfoProductName=RunDows'):
        assert entry in ISS

def test_build_verifies_application_exe_metadata():
    assert "(Get-Item -LiteralPath $finalExe).VersionInfo" in BUILD
    assert "[string]$product.CompanyName -ne 'mburakharput'" in BUILD
    assert "[string]$product.ProductName -ne 'RunDows'" in BUILD
