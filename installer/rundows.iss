#define AppName "RunDows"
#ifndef AppVersion
  #define AppVersion "0.9.31"
#endif
[Setup]
ShowLanguageDialog=yes
UsePreviousLanguage=yes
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
UninstallDisplayIcon={app}\RunDows.exe
[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[CustomMessages]
turkish.DesktopShortcut=Masaüstü kısayolu oluştur
english.DesktopShortcut=Create a desktop shortcut

[Files]
Source: "..\dist\RunDows\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\build\rundows.ico"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\RunDows"; Filename: "{app}\RunDows.exe"; IconFilename: "{app}\rundows.ico"
Name: "{autodesktop}\RunDows"; Filename: "{app}\RunDows.exe"; IconFilename: "{app}\rundows.ico"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopShortcut}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
[Run]
Filename: "{app}\RunDows.exe"; Description: "RunDows'u başlat"; Flags: nowait postinstall skipifsilent
