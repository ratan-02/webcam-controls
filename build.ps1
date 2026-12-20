param([string]$Python="python")
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$work=Join-Path $env:TEMP "CameraControls-build01"
New-Item -ItemType Directory -Force $work | Out-Null
& $Python -m PyInstaller --noconfirm --onedir --windowed --name CameraControls --collect-all cv2_enumerate_cameras --collect-all pyvirtualcam --workpath "$work\work" --specpath $work --distpath "$work\dist" camera_panel.py
if ($LASTEXITCODE) {throw "Build failed"}
$compiler="$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
if (!(Test-Path $compiler)) {$compiler="iscc.exe"}
& $compiler "/DBundle=$work\dist\CameraControls" setup.iss
if ($LASTEXITCODE) {throw "Installer failed"}
