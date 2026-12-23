param([string]$Python="python")
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
if (!(Test-Path "native\LenoraCamera.dll")) { & "$PSScriptRoot\native\build.ps1" -Python $Python; Set-Location $PSScriptRoot }
$work=Join-Path $env:TEMP "Lenora02-build"
New-Item -ItemType Directory -Force $work | Out-Null
& $Python -m PyInstaller --noconfirm --onedir --windowed --name Lenora --collect-all cv2_enumerate_cameras --icon "$PSScriptRoot\lenora.ico" --add-data "$PSScriptRoot\person.onnx;." --collect-binaries onnxruntime --exclude-module ziglang --exclude-module PySide6.QtQml --exclude-module PySide6.QtQuick --workpath "$work\work" --specpath $work --distpath "$work\dist" Lenora.py
if ($LASTEXITCODE) {throw "Build failed"}
$compiler="$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
if (!(Test-Path $compiler)) {$compiler="iscc.exe"}
& $compiler "/DBundle=$work\dist\Lenora" setup.iss
if ($LASTEXITCODE) {throw "Installer failed"}

