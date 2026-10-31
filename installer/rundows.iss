#define AppName "RunDows"
#ifndef AppVersion
  #define AppVersion "0.9.28"
#endif
[Setup]
AppId={{E1480BF4-3A9A-459A-A76B-9CA100A91FA2}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=mburakharput
AppPublisherURL=https://github.com/mburakharput
VersionInfoCompany=mburakharput
VersionInfoDescription=RunDows Windows Kurulum Paketi
VersionInfoProductName=RunDows
VersionInfoVersion={#AppVersion}
VersionInfoCopyright=© mburakharput
AppVerName=RunDows {#AppVersion}
DefaultDirName={localappdata}\Programs\RunDows
DefaultGroupName=RunDows
OutputDir=..\output
OutputBaseFilename=RunDows-{#AppVersion}-Setup-x64
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
SetupIconFile=..\build\rundows.ico
WizardImageFile=compiler:WizModernImage-IS.bmp
UninstallDisplayIcon={app}\RunDows.exe
[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\\Turkish.isl"

[Files]
Source: "..\dist\RunDows\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Icons]
Name: "{group}\RunDows"; Filename: "{app}\RunDows.exe"
Name: "{autodesktop}\RunDows"; Filename: "{app}\RunDows.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Masaüstü kısayolu oluştur"; GroupDescription: "Kısayollar:"
[Run]
Filename: "{app}\RunDows.exe"; Description: "RunDows'u başlat"; Flags: nowait postinstall skipifsilent
