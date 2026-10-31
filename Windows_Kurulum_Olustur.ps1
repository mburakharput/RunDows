# RunDows Windows installer builder. Requires Windows, Python 3.12/3.13, Inno Setup 6.
param([switch]$SkipTests)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$releaseConfig = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'release-config.json') -Raw | ConvertFrom-Json
$version = [string]$releaseConfig.version
$mainSource = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'main.py') -Raw -Encoding UTF8
$versionMatch = [regex]::Match($mainSource, '(?m)^APP_VERSION\s*=\s*["'']([^"'']+)["'']')
if (-not $versionMatch.Success) { throw 'main.py icinde APP_VERSION bulunamadi.' }
if ($versionMatch.Groups[1].Value -ne $version) { throw "Surum uyusmazligi: main.py=$($versionMatch.Groups[1].Value), release-config.json=$version" }
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw 'Python launcher (py) gerekli. Python 3.12, 3.13 veya 3.14 kurun.' }
$python = $null
foreach ($v in @('3.12','3.13','3.14')) {
  & py "-$v" -c 'import sys; print(sys.version)' 2>$null | Out-Null
  if ($LASTEXITCODE -eq 0) { $python = "-$v"; break }
}
if (-not $python) { throw 'Python 3.12, 3.13 veya 3.14 kurulu degil. Windows kurulum paketini derlemek icin desteklenen Python gerekli.' }
if (-not (Test-Path '.venv-build\Scripts\python.exe')) { & py $python -m venv .venv-build; if ($LASTEXITCODE -ne 0) { throw 'Sanal ortam olusturulamadi.' } }
$exe = Join-Path $PSScriptRoot '.venv-build\Scripts\python.exe'
& $exe -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip guncellemesi basarisiz.' }
& $exe -m pip install -r requirements.txt pyinstaller pytest pytest-qt
if ($LASTEXITCODE -ne 0) { throw 'Python bagimliliklari kurulamadi.' }
if (-not $SkipTests) {
  $env:QT_QPA_PLATFORM = 'offscreen'
  & $exe -m pytest tests -q
  if ($LASTEXITCODE -ne 0) { throw 'Testler basarisiz. Kurulum paketine devam edilmiyor.' }
}
& $exe -m PyInstaller --noconfirm --clean --windowed --onedir --name RunDows --add-data 'assets;assets' --collect-all nacl main.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller derlemesi basarisiz.' }
$builtExe = Join-Path $PSScriptRoot 'dist\RunDows\RunDows.exe'
$builtAssets = Join-Path $PSScriptRoot 'dist\RunDows\_internal\assets'
if (-not (Test-Path -LiteralPath $builtExe -PathType Leaf)) { throw 'PyInstaller cikti EXE dosyasi bulunamadi.' }
if (-not (Test-Path -LiteralPath $builtAssets -PathType Container)) { throw 'PyInstaller paketinde assets klasoru eksik.' }
$locations = @(
  (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'),
  (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
  (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe')
)
$iscc = $locations | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 bulunamadi. https://jrsoftware.org/isinfo.php adresinden kurun.' }
& $iscc "/DAppVersion=$version" 'installer\rundows.iss'
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup derlemesi basarisiz.' }
$setupFile = Join-Path $PSScriptRoot "output\RunDows-$version-Setup-x64.exe"
if (-not (Test-Path -LiteralPath $setupFile -PathType Leaf)) { throw 'Inno Setup tamamlandi ama kurulum EXE dosyasi bulunamadi.' }
Write-Host "KURULUM HAZIR: $PSScriptRoot\output\RunDows-$version-Setup-x64.exe" -ForegroundColor Green
