; Inno Setup script. Build: ISCC /DAppVersion=1.2.3 packaging\installer.iss  (after PyInstaller)
; Installs per-user (no admin needed to install/update); user data stays in %LOCALAPPDATA%\np-ap.
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6C1E7B52-3D7A-4E0B-9C1F-5A2B8D4E9F31}
AppName=np-ap
AppVersion={#AppVersion}
AppPublisher=np-ap
AppComments=Azur Promilia (JP) auto-daily - educational project
DefaultDirName={localappdata}\Programs\np-ap
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=np-ap-setup-{#AppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\np-ap.exe
SetupIconFile=..\assets\icon\np-ap.ico
; tell Explorer to refresh its icon cache after install/update, so shortcuts show the new icon
ChangesAssociations=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[InstallDelete]
; wipe old libraries first so removed/renamed files from older versions can't linger
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\np-ap\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\np-ap"; Filename: "{app}\np-ap.exe"
Name: "{autodesktop}\np-ap"; Filename: "{app}\np-ap.exe"; Tasks: desktopicon

[Run]
; also runs after a silent auto-update (no skipifsilent) -> app restarts itself; shellexec = UAC prompt
Filename: "{app}\np-ap.exe"; Description: "Start np-ap"; Flags: nowait postinstall shellexec
