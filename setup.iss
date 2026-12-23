[Setup]
AppId=LenoraDesktop
AppName=Lenora
AppVersion=0.2.2
DefaultDirName={localappdata}\Programs\Lenora
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=lenora.ico
OutputDir=..\release
OutputBaseFilename=Lenora-0.2.2-Windows-x64-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\Lenora.exe
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "notices\*"; DestDir: "{app}\notices"
Source: "{#Bundle}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "native\LenoraCamera.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "PERSON-LICENSE.txt"; DestDir: "{app}"
[Icons]
Name: "{userprograms}\Lenora"; Filename: "{app}\Lenora.exe"
Name: "{userdesktop}\Lenora v0.2"; Filename: "{app}\Lenora.exe"; Tasks: desktopicon
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "Lenora"; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\CLSID\{{9CF3747D-39F3-427E-B654-ED579A141682}\InprocServer32"; ValueType: string; ValueData: "{app}\LenoraCamera.dll"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\CLSID\{{9CF3747D-39F3-427E-B654-ED579A141682}\InprocServer32"; ValueType: string; ValueName: "ThreadingModel"; ValueData: "Both"
Root: HKCU; Subkey: "Software\Classes\CLSID\{{860BB310-5D01-11D0-BD3B-00A0C911CE86}\Instance\{{9CF3747D-39F3-427E-B654-ED579A141682}"; ValueType: string; ValueName: "FriendlyName"; ValueData: "Lenora Camera"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\CLSID\{{860BB310-5D01-11D0-BD3B-00A0C911CE86}\Instance\{{9CF3747D-39F3-427E-B654-ED579A141682}"; ValueType: string; ValueName: "CLSID"; ValueData: "{{9CF3747D-39F3-427E-B654-ED579A141682}"
[UninstallDelete]
Type: files; Name: "{localappdata}\Lenora\preferences.json"
[Run]
Filename: "{app}\Lenora.exe"; Description: "Open Lenora and set up a shortcut"; Flags: nowait postinstall skipifsilent
