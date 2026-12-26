; Inno Setup script: per-user install (no admin rights needed).
#define AppVersion GetEnv("TUNEBUBBLE_VERSION")

[Setup]
AppId={{6E1C2F4B-7A1D-4C1E-9B7E-3F2A5D8C9B10}
AppName=Tunebubble
AppVersion={#AppVersion}
AppPublisher=Guilherme Mandeli
AppPublisherURL=https://github.com/MandeliGui/tunebubble
DefaultDirName={localappdata}\Programs\Tunebubble
DefaultGroupName=Tunebubble
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=Tunebubble-Setup
SetupIconFile=tunebubble.ico
UninstallDisplayIcon={app}\Tunebubble.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "autostart"; Description: "Abrir o Tunebubble ao iniciar o Windows"; Flags: unchecked

[Files]
Source: "..\..\dist\Tunebubble\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Tunebubble"; Filename: "{app}\Tunebubble.exe"
Name: "{autodesktop}\Tunebubble"; Filename: "{app}\Tunebubble.exe"; Tasks: desktopicon
Name: "{userstartup}\Tunebubble"; Filename: "{app}\Tunebubble.exe"; Tasks: autostart

[Run]
Filename: "{app}\Tunebubble.exe"; Description: "{cm:LaunchProgram,Tunebubble}"; Flags: nowait postinstall skipifsilent
