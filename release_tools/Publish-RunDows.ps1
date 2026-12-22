#requires -Version 5.1
<#
RunDows verified publisher. Defaults to a dry run.
Local:   .\release_tools\Publish-RunDows.ps1 -LocalInstaller .\output\RunDows-0.9.28-Setup-x64.exe -InstallerSha256 <64hex>
Actions: .\release_tools\Publish-RunDows.ps1 -BuildRunId <id> -SourceCommit <40hex> -InstallerSha256 <64hex>
Only add -Publish after reviewing the output. Private key never enters GitHub.
#>
[CmdletBinding(DefaultParameterSetName='Local')]
param(
  [Parameter(Mandatory,ParameterSetName='Local')][string]$LocalInstaller,
  [Parameter(Mandatory,ParameterSetName='Actions')][long]$BuildRunId,
  [Parameter(Mandatory,ParameterSetName='Actions')][ValidatePattern('^[0-9a-fA-F]{40}$')][string]$SourceCommit,
  [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$InstallerSha256,
  [string]$KeyFile = (Join-Path $env:USERPROFILE 'Desktop\İmza Anahtarı\RunDows-İmza Anahtarı\release.key'),
  [switch]$Publish
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$signer = Join-Path $PSScriptRoot 'sign_release.py'
$config = Get-Content -LiteralPath (Join-Path $root 'release-config.json') -Raw | ConvertFrom-Json
$version = [string]$config.version
$tag = "RunDows-v$version"
$repository = 'mburakharput/uygulama-guncellemeleri'
$sourceRepository = 'mburakharput/RunDows'
if ($config.repository -ne $repository -or $config.tag_prefix -ne 'RunDows-v' -or $config.asset_prefix -ne 'RunDows') { throw 'Release config mismatch.' }
if ($config.signing_public_key -ne '3caba05bf5756fda0b8bc2ffe7b23c8087521dcfda67ce465d45cc6fd371c008') { throw 'Unexpected trusted public key.' }
if (!(Get-Command py -ErrorAction SilentlyContinue)) { throw 'Python launcher missing.' }
if (!(Get-Command gh -ErrorAction SilentlyContinue)) { throw 'GitHub CLI missing.' }
& gh auth status *> $null
if ($LASTEXITCODE -ne 0) { throw 'GitHub authentication required: gh auth login' }
if (!(Test-Path -LiteralPath $KeyFile -PathType Leaf)) { throw 'Private key not found.' }
$actualPublic = & py -3 $signer public --key-file $KeyFile
if ($LASTEXITCODE -ne 0 -or $actualPublic -ne "PUBLIC_KEY=$($config.signing_public_key)") { throw 'Private signing key mismatch.' }

$work = $null
try {
  if ($PSCmdlet.ParameterSetName -eq 'Actions') {
    $rawRun = & gh api "repos/$sourceRepository/actions/runs/$BuildRunId"
    if ($LASTEXITCODE -ne 0) { throw 'Cannot inspect GitHub Actions run.' }
    $run = $rawRun | ConvertFrom-Json
    if ($run.repository.full_name -ne $sourceRepository -or $run.event -ne 'workflow_dispatch' -or $run.status -ne 'completed' -or $run.conclusion -ne 'success' -or $run.head_branch -ne 'main' -or $run.head_sha -ne $SourceCommit) { throw 'Build provenance verification failed.' }
    $work = Join-Path ([IO.Path]::GetTempPath()) ('rundows-release-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $work | Out-Null
    & gh run download $BuildRunId --repo $sourceRepository --dir $work
    if ($LASTEXITCODE -ne 0) { throw 'GitHub artifact download failed.' }
    $exes = @(Get-ChildItem -LiteralPath $work -Recurse -File -Filter '*.exe')
    if ($exes.Count -ne 1) { throw 'Expected exactly one installer in build artifacts.' }
    $exe = $exes[0]
    $providedSums = @(Get-ChildItem -LiteralPath $work -Recurse -File -Filter 'SHA256SUMS.txt')
    if ($providedSums.Count -ne 1) { throw 'Expected exactly one SHA256SUMS.txt in build artifacts.' }
  } else {
    $exe = Get-Item -LiteralPath $LocalInstaller -ErrorAction Stop
    if ($exe.PSIsContainer) { throw 'Installer path must be a file.' }
    $providedSums = @()
    Write-Warning 'Local build: the EXE hash is verified, but the build source commit is not independently attested by GitHub Actions.'
  }
  $expectedName = [string]$exe.Name
  if ($expectedName -notmatch '^[A-Za-z0-9][A-Za-z0-9._ -]*\.exe$' -or $expectedName.Contains('..') -or $expectedName.Length -gt 180) { throw "Unsafe installer filename: $expectedName" }
  $hash = (Get-FileHash -LiteralPath $exe.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($hash -ne $InstallerSha256.ToLowerInvariant()) { throw 'SHA256 does not match supplied value.' }
  $expectedSum = "$hash  $expectedName"
  if ($providedSums.Count -eq 1 -and (Get-Content -LiteralPath $providedSums[0].FullName -Raw).Trim() -cne $expectedSum) { throw 'GitHub build checksum mismatch.' }
  $dir = $exe.DirectoryName
  $manifest = Join-Path $dir "RunDows-$version-manifest.json"
  $signature = "$manifest.sig"
  if (!(Test-Path -LiteralPath $manifest -PathType Leaf) -or !(Test-Path -LiteralPath $signature -PathType Leaf)) {
    & py -3 $signer sign --key-file $KeyFile --installer $exe.FullName
    if ($LASTEXITCODE -ne 0) { throw 'Offline signing failed.' }
  }
  & py -3 $signer verify --installer $exe.FullName
  if ($LASTEXITCODE -ne 0) { throw 'Signature or installer verification failed.' }
  if (!(Test-Path -LiteralPath $manifest -PathType Leaf) -or !(Test-Path -LiteralPath $signature -PathType Leaf)) { throw 'Signed release assets missing.' }

  # Do not overwrite the build artifact's checksum file in Actions mode.
  if ($providedSums.Count -eq 1) {
    $sums = $providedSums[0].FullName
  } else {
    $sums = Join-Path $dir 'SHA256SUMS.txt'
    # Only local builds regenerate checksum metadata; Actions artifacts remain immutable.
    # The installer SHA-256 and Ed25519 signature were checked above.
    if ((Test-Path -LiteralPath $sums) -and ((Get-Content -LiteralPath $sums -Raw).Trim() -cne $expectedSum)) {
      Write-Host 'Refreshing previous local checksum for the verified installer.' -ForegroundColor Yellow
    }
    [IO.File]::WriteAllText($sums, $expectedSum + "`n", [Text.Encoding]::ASCII)
  }
  # Listing releases avoids interpreting a normal 404 as a PowerShell native-command error.
  # Fail closed if the list cannot be retrieved.
  $releasesJson = & gh release list --repo $repository --limit 1000 --json tagName
  if ($LASTEXITCODE -ne 0) { throw 'Unable to check existing releases; refusing to publish.' }
  $releases = @($releasesJson | ConvertFrom-Json)
  if (@($releases | Where-Object { $_.tagName -ceq $tag }).Count -gt 0) {
    throw "Release $tag already exists. Refusing to overwrite."
  }
  Write-Host "CHECKS PASSED: $tag SHA256=$hash Ed25519=VALID Mode=$($PSCmdlet.ParameterSetName)" -ForegroundColor Green
  if (-not $Publish) { Write-Host 'DRY RUN: Nothing uploaded. Add -Publish only after review.'; return }
  $notes = "RunDows Windows x64 installer. SHA256: $hash. Signed manifest: Ed25519. Source repository is private."
  if ($PSCmdlet.ParameterSetName -eq 'Actions') { $notes += " Actions BuildRunId: $BuildRunId. SourceCommit: $SourceCommit." }
  & gh release create $tag $exe.FullName $sums $manifest $signature --repo $repository --title "RunDows $version - Windows" --notes $notes
  if ($LASTEXITCODE -ne 0) { throw 'GitHub release creation failed.' }
}
finally {
  if ($work -and (Test-Path -LiteralPath $work)) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
}
