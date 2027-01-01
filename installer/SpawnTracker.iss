#ifndef PayloadURL
  #error PayloadURL must be supplied when compiling the installer
#endif
#ifndef PayloadSHA256
  #error PayloadSHA256 must be supplied when compiling the installer
#endif
#ifndef PayloadSize
  #error PayloadSize must be supplied when compiling the installer
#endif

[Setup]
AppId={{9CC329D6-3452-4BF8-92D2-6C2541F67199}
AppName=SpawnTracker
AppVersion=1.0.0
AppVerName=SpawnTracker 1.0.0
DefaultDirName={code:GetDefaultInstallDir}
DefaultGroupName=SpawnTracker
DisableProgramGroupPage=yes
UninstallDisplayName=SpawnTracker
UninstallDisplayIcon={app}\SpawnTracker.exe
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
ArchiveExtraction=auto
OutputBaseFilename=SpawnTracker-Setup

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "{#PayloadURL}"; DestDir: "{app}"; DestName: "SpawnTracker-Payload.zip"; ExternalSize: {#PayloadSize}; Hash: "{#PayloadSHA256}"; Flags: external download extractarchive ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\SpawnTracker"; Filename: "{app}\SpawnTracker.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\SpawnTracker"; Filename: "{app}\SpawnTracker.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\SpawnTracker.exe"; Description: "Launch SpawnTracker"; Flags: nowait postinstall skipifsilent

[Code]
function GetDefaultInstallDir(Param: String): String;
var
  LocalAppData: String;
begin
  LocalAppData := GetEnv('LOCALAPPDATA');
  if LocalAppData = '' then
    RaiseException('The LOCALAPPDATA environment variable is not available.');
  Result := AddBackslash(LocalAppData) + 'Programs\SpawnTracker';
end;
