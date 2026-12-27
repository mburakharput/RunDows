# RunDows Windows installer builder. Uses installed Python 3 and Inno Setup 6.
param([switch]$SkipTests)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$releaseConfig = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'release-config.json') -Raw | ConvertFrom-Json
$version = [string]$releaseConfig.version
$mainSource = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'main.py') -Raw -Encoding UTF8
$versionMatch = [regex]::Match($mainSource, '(?m)^APP_VERSION\s*=\s*["'']([^"'']+)["'']')
if (-not $versionMatch.Success) { throw 'main.py icinde APP_VERSION bulunamadi.' }
if ($versionMatch.Groups[1].Value -ne $version) { throw "Surum uyusmazligi: main.py=$($versionMatch.Groups[1].Value), release-config.json=$version" }
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw 'Python launcher (py) bulunamadi.' }
# Use the same default Python 3 launcher as local tests: py -3.
# Probing absent -3.12/-3.13 runtimes can trigger terminating PowerShell errors.
$python = '-3'
try {
  $detected = & py $python -c 'import sys; print(str(sys.version_info.major)+chr(46)+str(sys.version_info.minor))' 2>&1
  if ($LASTEXITCODE -ne 0) { throw 'Python 3 baslatilamadi.' }
  $detectedVersion = [version]([string]$detected).Trim()
} catch {
  throw "Python 3 algilanamadi. Once py -3 --version komutunu kontrol edin. Ayrinti: $_"
}
$venvPython = Join-Path $PSScriptRoot '.venv-build\Scripts\python.exe'
if (Test-Path -LiteralPath $venvPython -PathType Leaf) {
  $venvVersion = & $venvPython -c 'import sys; print(str(sys.version_info.major)+chr(46)+str(sys.version_info.minor))'
  if ($LASTEXITCODE -ne 0 -or ([string]$venvVersion).Trim() -ne $detectedVersion.ToString(2)) {
    throw 'Mevcut .venv-build farkli bir Python surumu kullaniyor. Bu klasoru yeniden olusturun.'
  }
} else {
  & py $python -m venv .venv-build
  if ($LASTEXITCODE -ne 0) { throw 'Sanal ortam olusturulamadi.' }
}
$exe = Join-Path $PSScriptRoot '.venv-build\Scripts\python.exe'
& $exe -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip guncellemesi basarisiz.' }
& $exe -m pip install -r requirements.txt pyinstaller pytest pytest-qt pillow
if ($LASTEXITCODE -ne 0) { throw 'Python bagimliliklari kurulamadi.' }
if (-not $SkipTests) {
  $env:QT_QPA_PLATFORM = 'offscreen'
  & $exe -m pytest tests -q
  if ($LASTEXITCODE -ne 0) { throw 'Testler basarisiz. Kurulum paketine devam edilmiyor.' }
}
& $exe (Join-Path $PSScriptRoot 'scripts/build/icon.py')
if ($LASTEXITCODE -ne 0) { throw 'RunDows Windows simgesi olusturulamadi.' }
$iconFile = Join-Path $PSScriptRoot 'build\rundows.ico'
if (-not (Test-Path -LiteralPath $iconFile -PathType Leaf)) { throw 'Windows ICO dosyasi bulunamadi.' }
& $exe (Join-Path $PSScriptRoot 'scripts/build/version_info.py')
if ($LASTEXITCODE -ne 0) { throw 'Windows surum ve yayinci bilgileri olusturulamadi.' }
$versionFile = Join-Path $PSScriptRoot 'build\version_info.txt'
if (-not (Test-Path -LiteralPath $versionFile -PathType Leaf)) { throw 'Windows surum bilgisi dosyasi eksik.' }
# PyNaCl relies on cffi's native _cffi_backend extension at runtime.
& $exe -c 'import _cffi_backend; from nacl.signing import VerifyKey; print(12345)'
if ($LASTEXITCODE -ne 0) { throw 'Guncelleme dogrulamasi icin _cffi_backend eksik.' }
& $exe -m PyInstaller --noconfirm --clean --windowed --onedir --name RunDows --icon $iconFile --version-file $versionFile --hidden-import _cffi_backend --collect-all cffi --collect-all nacl --add-data 'assets;assets' main.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller derlemesi basarisiz.' }
$builtExe = Join-Path $PSScriptRoot 'dist\RunDows\RunDows.exe'
$builtAssets = Join-Path $PSScriptRoot 'dist\RunDows\_internal\assets'
if (-not (Test-Path -LiteralPath $builtExe -PathType Leaf)) { throw 'PyInstaller cikti EXE dosyasi bulunamadi.' }
if (-not (Test-Path -LiteralPath $builtAssets -PathType Container)) { throw 'PyInstaller paketinde assets klasoru eksik.' }
$cffiBackend = @(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'dist\RunDows\_internal') -Recurse -File -Filter '*_cffi_backend*.pyd' -ErrorAction SilentlyContinue)
if ($cffiBackend.Count -eq 0) { throw 'Paketlenmis EXE icinde _cffi_backend.pyd eksik; guncelleme dogrulamasi calismayacak.' }
Write-Host 'Paket icindeki _cffi_backend modulu dogrulandi.' -ForegroundColor Green
$locations = @(
  (Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'),
  (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
  (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe')
)
$iscc = $locations | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 bulunamadi. https://jrsoftware.org/isinfo.php adresinden kurun.' }
# Paketleme Merkezi may supply a temporary, reviewed .iss under installer/.
# Reject paths outside installer/; keep the permanent .iss unchanged.
$setupPath = Join-Path $PSScriptRoot 'installer\rundows.iss'
if ($env:PM_INNO_SETUP_SCRIPT) {
  $candidate = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot $env:PM_INNO_SETUP_SCRIPT))
  $installerDirectory = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot 'installer'))
  if ([System.IO.Path]::GetExtension($candidate) -ine '.iss' -or
      [System.IO.Path]::GetDirectoryName($candidate) -ine $installerDirectory -or
      -not (Test-Path -LiteralPath $candidate -PathType Leaf)) {
    throw 'Gecersiz PM_INNO_SETUP_SCRIPT: dosya installer klasorunde mevcut .iss olmali.'
  }
  $setupPath = $candidate
}
& $iscc "/DAppVersion=$version" $setupPath
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup derlemesi basarisiz.' }
$setupFile = Join-Path $PSScriptRoot "output\RunDows-$version-Setup-x64.exe"
if (-not (Test-Path -LiteralPath $setupFile -PathType Leaf)) { throw 'Inno Setup tamamlandi ama kurulum EXE dosyasi bulunamadi.' }
foreach ($path in @($builtExe, $setupFile)) {
  $info = (Get-Item -LiteralPath $path).VersionInfo
  if (([string]$info.CompanyName).Trim() -ne 'mburakharput') {
    throw "Yayinci bilgisi eksik veya yanlis: $path (CompanyName=$($info.CompanyName))"
  }
  if (([string]$info.ProductName).Trim() -ne 'RunDows') {
    throw "Urun bilgisi yanlis: $path (ProductName=$($info.ProductName))"
  }
}
Write-Host 'EXE ve Setup yayinci bilgileri dogrulandi: mburakharput' -ForegroundColor Green
Write-Host "KURULUM HAZIR: $PSScriptRoot\output\RunDows-$version-Setup-x64.exe" -ForegroundColor Green
