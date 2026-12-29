#define AppName "Plutana Client"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#define AppPublisher "Plutana"
#define SourceDir "dist\Plutana-Client"

[Setup]
AppId={{8E8B6D13-9A4B-4F9B-9D0E-1F7B6A2C5165}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={localappdata}\Programs\Plutana Client
DefaultGroupName=Plutana Client
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
OutputDir=dist
OutputBaseFilename=Plutana-Client-Setup
UninstallDisplayIcon={app}\Plutana-Launcher.exe
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
WizardSizePercent=100
SetupLogging=yes
Uninstallable=yes
; The launcher stores its portable game files beside itself, so the default
; per-user install path is writable without requiring administrator access.

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked
Name: "reinstallfiles"; Description: "Force reinstall all launcher files"; GroupDescription: "Repair options:"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\.minecraft"

[Icons]
Name: "{autoprograms}\Plutana Client"; Filename: "{app}\Plutana-Launcher.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Plutana Client"; Filename: "{app}\Plutana-Launcher.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
; Intentionally no automatic launch: installation finishes without starting Minecraft.

[Code]
function IsUpgradeInstall: Boolean;
var
  InstalledVersion: string;
begin
  Result := RegQueryStringValue(
    HKCU,
    'Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{8E8B6D13-9A4B-4F9B-9D0E-1F7B6A2C5165}_is1',
    'DisplayVersion',
    InstalledVersion
  ) and (CompareText(InstalledVersion, '{#AppVersion}') <> 0);
end;
