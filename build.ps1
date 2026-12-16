# Build Deslib release zip (Deslib.exe + Uninstall.exe + library.json)
#   .\build.ps1            -> single-file Deslib.exe + Uninstall.exe + library.json + .zip
#   .\build.ps1 -UseGlobal -> build with current Python instead of creating .venv-build
param([switch]$UseGlobal)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if ($UseGlobal) {
    $py = "python"
} else {
    $venv = Join-Path $PSScriptRoot ".venv-build"
    $py = Join-Path $venv "Scripts\python.exe"
    if (-not (Test-Path $py)) {
        Write-Host "Creating clean build environment (.venv-build)..." -ForegroundColor Cyan
        python -m venv $venv
        if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
    }
    & $py -m pip install --upgrade pip | Out-Null
    & $py -m pip install -r requirements.txt pyinstaller
    if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
}

& $py tools\make_icon.py
if ($LASTEXITCODE -ne 0) { throw "icon generation failed" }

Remove-Item Env:DESLIB_ONEDIR -ErrorAction SilentlyContinue
& $py -m PyInstaller --noconfirm --clean Deslib.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

& $py tools\make_package.py
if ($LASTEXITCODE -ne 0) { throw "Package assembly failed" }

Write-Host ""
Write-Host "Release package ready in dist\:" -ForegroundColor Green
Get-ChildItem dist\*.zip | Select-Object Name, @{n='SizeMB';e={[math]::Round($_.Length/1MB,1)}} | Format-Table -AutoSize
