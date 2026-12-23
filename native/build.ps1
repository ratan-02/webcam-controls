param([string]$Python="python")
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
& $Python -m ziglang c++ -target x86_64-windows-gnu -shared -nostdlib++ -fno-exceptions -fno-rtti -O2 -s lenora.cpp -o LenoraCamera.dll -lole32 -luuid -lstrmiids
if ($LASTEXITCODE) {throw "LenoraCamera.dll compilation failed"}
