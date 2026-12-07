# Builds the release artifacts.
#
# The repo holds no signing material: export_presets.cfg keeps
# package/signed=false, Godot writes an unsigned APK, and this script aligns
# and signs it with apksigner using the keystore kept outside the project
# (%APPDATA%\Godot\keystores). Nothing secret ever enters the repository.
#
#   pwsh tools/export_release.ps1               # android + windows
#   pwsh tools/export_release.ps1 -AndroidOnly
#   pwsh tools/export_release.ps1 -WindowsOnly

param(
    [switch]$AndroidOnly,
    [switch]$WindowsOnly
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$build = Join-Path $root 'build'
$outApk = Join-Path $build 'Gambit-arm64-v8a.apk'

$ksDir = Join-Path $env:APPDATA 'Godot/keystores'
$keystore = Join-Path $ksDir 'gambit-release.keystore'
$passFile = Join-Path $ksDir 'gambit-release.pass'
$alias = 'gambit'

$sdk = Join-Path $env:LOCALAPPDATA 'Android/Sdk'
$buildTools = Join-Path $sdk 'build-tools/36.0.0'
$zipalign = Join-Path $buildTools 'zipalign.exe'
$apksigner = Join-Path $buildTools 'apksigner.bat'

function Invoke-Godot([string[]]$arguments) {
    $proc = Start-Process godot -ArgumentList $arguments -WorkingDirectory $root `
        -NoNewWindow -Wait -PassThru `
        -RedirectStandardOutput (Join-Path $env:TEMP 'gambit_export.out') `
        -RedirectStandardError (Join-Path $env:TEMP 'gambit_export.err')
    Get-Content (Join-Path $env:TEMP 'gambit_export.out') -Tail 3 -ErrorAction SilentlyContinue |
        ForEach-Object { Write-Host "  $_" }
    return $proc.ExitCode
}

New-Item -ItemType Directory -Force $build | Out-Null

if (-not $WindowsOnly) {
    if (-not (Test-Path $keystore) -or -not (Test-Path $passFile)) {
        throw "release keystore not found at $ksDir (see README: Signing)"
    }
    $unsigned = Join-Path $build 'Gambit-unsigned.apk'
    $aligned = Join-Path $build 'Gambit-aligned.apk'

    Write-Host 'exporting Android (unsigned, arm64-v8a)'
    $code = Invoke-Godot @('--headless', '--path', $root, '--export-release', 'Android', $unsigned)
    if ($code -ne 0) { throw "android export failed ($code)" }

    Write-Host 'aligning and signing'
    & $zipalign -f -p 4 $unsigned $aligned
    if ($LASTEXITCODE -ne 0) { throw "zipalign failed ($LASTEXITCODE)" }

    $env:GAMBIT_KS_PASS = (Get-Content $passFile -Raw).Trim()
    & $apksigner sign --ks $keystore --ks-key-alias $alias --ks-pass 'env:GAMBIT_KS_PASS' --out $outApk $aligned
    if ($LASTEXITCODE -ne 0) { throw "apksigner failed ($LASTEXITCODE)" }
    Remove-Item Env:GAMBIT_KS_PASS

    & $apksigner verify --print-certs $outApk |
        Select-String -Pattern 'certificate DN|SHA-256' | Select-Object -First 2 |
        ForEach-Object { Write-Host "  $_" }

    Remove-Item $unsigned, $aligned -Force
    Write-Host "signed: $outApk"
}

if (-not $AndroidOnly) {
    Write-Host 'exporting Windows Desktop'
    $code = Invoke-Godot @('--headless', '--path', $root, '--export-release', '"Windows Desktop"',
                           (Join-Path $build 'Gambit.exe'))
    if ($code -ne 0) { throw "windows export failed ($code)" }
}

Write-Host 'done'
