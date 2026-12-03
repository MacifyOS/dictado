; Inno Setup script for Dictado on Windows. Built by build.ps1:
;   ISCC /DAppVersion=0.4.0 /DNumericVersion=0.4.0 dictado.iss
; Installs for the current user only (no administrator rights needed).

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#ifndef NumericVersion
  #define NumericVersion "0.0.0"
#endif

[Setup]
AppId={{6B0E1E2A-8C9B-4F5D-9A51-0D1C7A7E2F31}
AppName=Dictado
AppVersion={#AppVersion}
AppVerName=Dictado {#AppVersion}
AppPublisher=Ubuntu Tools
AppPublisherURL=https://ubuntutools.github.io/dictado/
AppSupportURL=https://github.com/UbuntuTools/dictado/issues
AppUpdatesURL=https://github.com/UbuntuTools/dictado/releases
VersionInfoVersion={#NumericVersion}
DefaultDirName={localappdata}\Programs\Dictado
DefaultGroupName=Dictado
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=DictadoSetup
SetupIconFile=dictado.ico
UninstallDisplayIcon={app}\Dictado.exe
LicenseFile=..\..\LICENSE
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "startup"; Description: "Start Dictado when I sign in"; GroupDescription: "Options:"

[Files]
Source: "..\..\dist\Dictado\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Dictado"; Filename: "{app}\Dictado.exe"
Name: "{userstartup}\Dictado"; Filename: "{app}\Dictado.exe"; Tasks: startup

[Run]
Filename: "{app}\Dictado.exe"; Description: "Start Dictado now"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C taskkill /IM Dictado.exe /F"; Flags: runhidden; RunOnceId: "StopDictado"
