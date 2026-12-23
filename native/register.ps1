param([switch]$Remove)
$ErrorActionPreference="Stop"
$id='{9CF3747D-39F3-427E-B654-ED579A141682}'
$root='HKCU:\Software\Classes\CLSID'
$cls="$root\$id"
$device="$root\{860BB310-5D01-11D0-BD3B-00A0C911CE86}\Instance\$id"
if ($Remove) {
 foreach($key in @($cls,$device)) {
  if(Test-Path -LiteralPath $key){Remove-Item -LiteralPath $key -Recurse -Force}
 }
 return
}
$path=(Resolve-Path "$PSScriptRoot\LenoraCamera.dll").Path
New-Item "$cls\InprocServer32" -Force | Out-Null
Set-Item "$cls\InprocServer32" -Value $path
Set-ItemProperty "$cls\InprocServer32" ThreadingModel Both
New-Item $device -Force | Out-Null
Set-ItemProperty $device FriendlyName "Lenora Camera"
Set-ItemProperty $device CLSID $id
