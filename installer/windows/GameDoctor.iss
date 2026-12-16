#define ProductName "Game Doctor"
#define ProductVersion "0.1.0"
#define ExecutableName "GameDoctor.exe"

[Setup]
AppId={{E86D8939-70B2-4DD4-9D31-25A65A4B838D}
AppName={#ProductName}
AppVersion={#ProductVersion}
AppPublisher=Game Doctor
DefaultDirName={autopf}\Game Doctor
DefaultGroupName={#ProductName}
OutputDir=..\..\dist
OutputBaseFilename=GameDoctor-Windows-Setup
ArchitecturesInstallIn64BitMode=x64
ArchitecturesAllowed=x64
PrivilegesRequired=admin
WizardStyle=modern
UninstallDisplayIcon={app}\{#ExecutableName}
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\..\dist\GameDoctor\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#ProductName}"; Filename: "{app}\{#ExecutableName}"
Name: "{autodesktop}\{#ProductName}"; Filename: "{app}\{#ExecutableName}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Run]
Filename: "{app}\{#ExecutableName}"; Description: "Launch {#ProductName}"; Flags: postinstall nowait skipifsilent
