"""Windows build embeds the product icon in both executable and Setup EXE."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BUILD=(ROOT/'build-windows.ps1').read_text(encoding='utf-8')
SETUP=(ROOT/'installer'/'rundows.iss').read_text(encoding='utf-8')
ICON=(ROOT/'scripts/build/icon.py').read_text(encoding='utf-8')

def test_icon_is_generated_from_original_svg():
    assert "SOURCE=ROOT/'assets'/'rundows.svg'" in ICON
    assert "OUTPUT=ROOT/'build'/'rundows.ico'" in ICON
    assert 'QSvgRenderer(' in ICON
    assert "format='ICO'" in ICON

def test_application_exe_and_retained_template_receive_icon():
    assert "& $venvPython (Join-Path $projectRoot 'scripts/build/icon.py')" in BUILD
    assert '--icon $icon' in BUILD
    assert "SetupIconFile=..\\build\\rundows.ico" in SETUP
    assert 'pillow' in BUILD

def test_installed_shortcuts_use_rundows_icon():
    assert 'Source: "..\\build\\rundows.ico"; DestDir: "{app}"' in SETUP
    assert 'Name: "{group}\\RunDows"; Filename: "{app}\\RunDows.exe"; IconFilename: "{app}\\rundows.ico"' in SETUP
    assert 'Name: "{autodesktop}\\RunDows"; Filename: "{app}\\RunDows.exe"; IconFilename: "{app}\\rundows.ico"' in SETUP
