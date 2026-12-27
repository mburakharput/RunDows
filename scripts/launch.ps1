$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot

if (-not (Test-Path -LiteralPath (Join-Path $projectRoot 'main.py'))) {
    Write-Host 'main.py bulunamadi. Dosyalari ZIP icinden cikartip tekrar deneyin.' -ForegroundColor Red
    exit 1
}

$python = $null
$pythonArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 --version 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        $python = 'py'
        $pythonArgs = @('-3')
    }
}
if (-not $python -and (Get-Command python -ErrorAction SilentlyContinue)) {
    & python --version 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $python = 'python' }
}
if (-not $python) {
    Write-Host 'Python 3 bulunamadi. Python yukleyip tekrar deneyin.' -ForegroundColor Red
    exit 1
}

& $python @pythonArgs -c 'import PySide6' 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'PySide6 kurulu degil.' -ForegroundColor Yellow
    $answer = Read-Host 'requirements.txt icindeki gerekli paketleri yuklemek ister misiniz? (E/H)'
    if ($answer -notin @('E','e','EVET','evet','Y','y','YES','yes')) {
        Write-Host 'Kurulum iptal edildi.'
        exit 1
    }
    & $python @pythonArgs -m pip install -r (Join-Path $projectRoot 'requirements.txt')
    if ($LASTEXITCODE -ne 0) {
        Write-Host 'Bagimlilik yuklemesi basarisiz.' -ForegroundColor Red
        exit 1
    }
}

# Testlerin offscreen ayari uygulamanin gorunurlugunu engellemesin.
if ($env:QT_QPA_PLATFORM -eq 'offscreen') {
    Remove-Item Env:QT_QPA_PLATFORM
}
Write-Host 'RunDows baslatiliyor...' -ForegroundColor Cyan
& $python @pythonArgs (Join-Path $projectRoot 'main.py')
if ($LASTEXITCODE -ne 0) {
    Write-Host "RunDows hata koduyla kapandi: $LASTEXITCODE" -ForegroundColor Red
    exit 1
}
exit 0
