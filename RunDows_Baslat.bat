@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0RunDows_Baslat.ps1"
if errorlevel 1 (
  echo.
  echo RunDows baslatilamadi. Yukaridaki hata mesajini kontrol edin.
  pause
)
endlocal
