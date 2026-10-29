@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Windows_Kurulum_Olustur.ps1"
if errorlevel 1 (
 echo.
 echo Derleme basarisiz. Yukaridaki hatalari inceleyin.
 pause
 exit /b 1
)
echo.
echo Kurulum dosyasi output klasorunde.
pause
