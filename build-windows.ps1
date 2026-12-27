# RunDows stand-alone Windows application build. No setup creation or publishing.
[CmdletBinding()]
param(
    [string]$Version,
    [switch]$SkipTests
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$projectRoot = $PSScriptRoot
$oldLocation = Get-Location
$mainFile = Join-Path $projectRoot 'main.py'
$releaseFile = Join-Path $projectRoot 'release-config.json'
$originalMain = $null
$originalRelease = $null
$stamped = $false

try {
    # Validate before dependency installation, tests, source stamping or cleanup.
    if ([string]::IsNullOrWhiteSpace($Version)) {
        throw 'Sürüm zorunludur. Örnek: .\build-windows.ps1 -Version 1.0.0'
    }
    if ($Version -cnotmatch '^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:\.(0|[1-9][0-9]*))?$') {
        throw "Geçersiz sürüm '$Version'. Yalnızca 1.0.0 veya 1.0.0.0 biçimi desteklenir."
    }
    foreach ($part in $Version.Split('.')) {
        if ([int64]::Parse($part) -gt 65535) {
            throw "Geçersiz sürüm '$Version'. Windows sürüm bileşenleri 0-65535 arasında olmalıdır."
        }
    }
    if (-not (Test-Path -LiteralPath $mainFile -PathType Leaf) -or
        -not (Test-Path -LiteralPath $releaseFile -PathType Leaf)) {
        throw 'main.py veya release-config.json proje kökünde bulunamadı.'
    }
    Set-Location -LiteralPath $projectRoot

    if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
        throw 'Python launcher bulunamadı. Windows üzerinde py -3 komutunu kurun.'
    }
    $python = '-3'
    $detected = & py $python -c 'import sys; print(str(sys.version_info.major)+chr(46)+str(sys.version_info.minor))'
    if ($LASTEXITCODE -ne 0) { throw 'Python 3 çalıştırılamadı.' }
    $venvPython = Join-Path $projectRoot '.venv-build\Scripts\python.exe'
    if (Test-Path -LiteralPath $venvPython -PathType Leaf) {
        $venvVersion = & $venvPython -c 'import sys; print(str(sys.version_info.major)+chr(46)+str(sys.version_info.minor))'
        if ($LASTEXITCODE -ne 0 -or ([string]$venvVersion).Trim() -ne ([string]$detected).Trim()) {
            throw 'Mevcut .venv-build farklı bir Python sürümü kullanıyor. Sanal ortamı yeniden oluşturun.'
        }
    } else {
        & py $python -m venv (Join-Path $projectRoot '.venv-build')
        if ($LASTEXITCODE -ne 0) { throw 'Derleme sanal ortamı oluşturulamadı.' }
    }
    & $venvPython -m pip install -r (Join-Path $projectRoot 'requirements.txt') pyinstaller pytest pytest-qt pillow
    if ($LASTEXITCODE -ne 0) { throw 'Bağımlılık kurulumu başarısız.' }
    if (-not $SkipTests) {
        $previousQt = [Environment]::GetEnvironmentVariable('QT_QPA_PLATFORM','Process')
        try {
            $env:QT_QPA_PLATFORM = 'offscreen'
            & $venvPython -m pytest -q (Join-Path $projectRoot 'tests')
            if ($LASTEXITCODE -ne 0) { throw 'Testler başarısız; EXE derlemesi başlatılmadı.' }
        } finally {
            [Environment]::SetEnvironmentVariable('QT_QPA_PLATFORM',$previousQt,'Process')
        }
    }

    # The source repository keeps its original version; the compiled app uses -Version.
    $originalMain = [System.IO.File]::ReadAllBytes($mainFile)
    $originalRelease = [System.IO.File]::ReadAllBytes($releaseFile)
    $source = [System.IO.File]::ReadAllText($mainFile,[System.Text.Encoding]::UTF8)
    $match = [regex]::Match($source, '(?m)^APP_VERSION\s*=\s*["'']([^"'']+)["'']')
    if (-not $match.Success) { throw 'main.py içinde APP_VERSION bulunamadı.' }
    $configuration = Get-Content -LiteralPath $releaseFile -Raw -Encoding UTF8 | ConvertFrom-Json
    if (-not $configuration.version) { throw 'release-config.json içinde version alanı eksik.' }
    if ($match.Groups[1].Value -ne [string]$configuration.version) { throw 'main.py ve release-config.json kaynak sürümleri uyuşmuyor.' }
    $stamped = $true
    $source = $source.Remove($match.Index,$match.Length).Insert($match.Index,('APP_VERSION = "' + $Version + '"'))
    [System.IO.File]::WriteAllText($mainFile,$source,[System.Text.UTF8Encoding]::new($false))
    $configuration.version = $Version
    $configText = $configuration | ConvertTo-Json -Depth 15
    [System.IO.File]::WriteAllText($releaseFile,$configText,[System.Text.UTF8Encoding]::new($false))

    & $venvPython (Join-Path $projectRoot 'scripts/build/icon.py')
    if ($LASTEXITCODE -ne 0) { throw 'Windows uygulama simgesi üretilemedi.' }
    & $venvPython (Join-Path $projectRoot 'scripts/build/version_info.py')
    if ($LASTEXITCODE -ne 0) { throw 'Windows EXE sürüm kaynak dosyası üretilemedi.' }
    $icon = Join-Path $projectRoot 'build\rundows.ico'
    $versionResource = Join-Path $projectRoot 'build\version_info.txt'
    if (-not (Test-Path -LiteralPath $icon -PathType Leaf)) { throw 'Windows ikon dosyası eksik.' }
    if (-not (Test-Path -LiteralPath $versionResource -PathType Leaf)) { throw 'Windows sürüm bilgisi eksik.' }
    & $venvPython -c 'import _cffi_backend; from nacl.signing import VerifyKey'
    if ($LASTEXITCODE -ne 0) { throw 'Güncelleme doğrulaması için cffi/PyNaCl eksik.' }

    $dist = Join-Path $projectRoot 'dist'
    $intermediate = Join-Path $projectRoot 'build\pyinstaller-output'
    if (Test-Path -LiteralPath $dist) { Remove-Item -LiteralPath $dist -Recurse -Force }
    if (Test-Path -LiteralPath $intermediate) { Remove-Item -LiteralPath $intermediate -Recurse -Force }
    $buildMetadata = Join-Path $projectRoot 'windows-build.json'
    if (Test-Path -LiteralPath $buildMetadata) { Remove-Item -LiteralPath $buildMetadata -Force }
    $work = Join-Path $projectRoot 'build\pyinstaller-work'
    $spec = Join-Path $projectRoot 'build'
    & $venvPython -m PyInstaller --noconfirm --clean --windowed --onedir --name RunDows `
        --distpath $intermediate --workpath $work --specpath $spec `
        --icon $icon --version-file $versionResource --hidden-import _cffi_backend `
        --collect-all cffi --collect-all nacl --add-data "assets;assets" `
        (Join-Path $projectRoot 'main.py')
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller derlemesi başarısız.' }
    $compiled = Join-Path $intermediate 'RunDows'
    $mainExe = Join-Path $compiled 'RunDows.exe'
    if (-not (Test-Path -LiteralPath $mainExe -PathType Leaf)) { throw 'Ana RunDows.exe derleme çıktısında bulunamadı.' }
    New-Item -ItemType Directory -Path $dist -Force | Out-Null
    Get-ChildItem -LiteralPath $compiled -Force | Move-Item -Destination $dist -Force
    $finalExe = Join-Path $dist 'RunDows.exe'
    $internal = Join-Path $dist '_internal'
    if (-not (Test-Path -LiteralPath $finalExe -PathType Leaf)) { throw 'dist kökünde RunDows.exe bulunamadı.' }
    if (-not (Test-Path -LiteralPath (Join-Path $internal 'assets') -PathType Container)) { throw 'Uygulama varlıkları eksik.' }
    $cffiFiles = @(Get-ChildItem -LiteralPath $internal -Recurse -File -Filter '*_cffi_backend*.pyd')
    if ($cffiFiles.Count -eq 0) { throw 'Paketlenen _cffi_backend modülü eksik.' }
    $product = (Get-Item -LiteralPath $finalExe).VersionInfo
    if ([string]$product.ProductName -ne 'RunDows' -or [string]$product.CompanyName -ne 'mburakharput') {
        throw 'Windows EXE ürün veya yayıncı bilgileri bekleneni karşılamıyor.'
    }
    if ([string]$product.ProductVersion -ne $Version) {
        throw "Windows EXE ürün sürümü uyuşmuyor: $($product.ProductVersion) (beklenen $Version)"
    }
    if ([string]$product.FileVersion -ne $Version) {
        throw "Windows EXE dosya sürümü uyuşmuyor: $($product.FileVersion) (beklenen $Version)"
    }
    $metadata = [ordered]@{ executable = 'RunDows.exe'; version = $Version }
    [System.IO.File]::WriteAllText($buildMetadata,($metadata | ConvertTo-Json -Depth 3),[System.Text.UTF8Encoding]::new($false))
    Write-Host "RunDows derlendi: $finalExe (sürüm $Version)" -ForegroundColor Green
    Write-Host 'Kurucu/Setup üretilmedi; dist hazır.' -ForegroundColor Green
} catch {
    Write-Error "RunDows derlemesi başarısız: $($_.Exception.Message)" -ErrorAction Continue
    exit 1
} finally {
    if ($stamped) {
        [System.IO.File]::WriteAllBytes($mainFile,$originalMain)
        [System.IO.File]::WriteAllBytes($releaseFile,$originalRelease)
    }
    Set-Location $oldLocation
}
