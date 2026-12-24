[Setup]
AppId=CameraControlsDesktop01
AppName=Camera Controls
AppVersion=0.1.1
DefaultDirName={localappdata}\Programs\Camera Controls
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputDir=..\release
OutputBaseFilename=Camera-Controls-0.1.1-Windows-x64-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\CameraControls.exe
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
[Files]
Source: "{#Bundle}\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "GUIDE.md"; DestDir: "{app}"
[Icons]
Name: "{userprograms}\Camera Controls"; Filename: "{app}\CameraControls.exe"
Name: "{userdesktop}\Camera Controls v0.1"; Filename: "{app}\CameraControls.exe"; Tasks: desktopicon
[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "CameraControls01"; Flags: uninsdeletevalue
[UninstallDelete]
Type: files; Name: "{localappdata}\CameraControls\shortcut.json"
[Run]
Filename: "{app}\CameraControls.exe"; Description: "Open Camera Controls and set up a shortcut"; Flags: nowait postinstall skipifsilent
