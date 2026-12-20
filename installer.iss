; =============================================================================
; installer.iss – StudyWithMe kurulum sihirbazı (Inno Setup)
; Kullanıcı Setup.exe'yi çalıştırır → Program Files benzeri klasöre kurulur,
; Başlat menüsü + (isteğe bağlı) masaüstü kısayolu oluşturulur.
; =============================================================================
#ifndef MyAppVersion
  #define MyAppVersion "1.0"
#endif

[Setup]
AppName=StudyWithMe
AppVersion={#MyAppVersion}
AppPublisher=Elanur Tuana
DefaultDirName={autopf}\StudyWithMe
DefaultGroupName=StudyWithMe
OutputDir=installer_out
OutputBaseFilename=StudyWithMe-Setup
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\StudyWithMe.exe
PrivilegesRequired=lowest
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstüne kısayol oluştur"; GroupDescription: "Ek görevler:"

[Files]
Source: "dist\StudyWithMe.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\StudyWithMe"; Filename: "{app}\StudyWithMe.exe"
Name: "{autodesktop}\StudyWithMe"; Filename: "{app}\StudyWithMe.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\StudyWithMe.exe"; Description: "StudyWithMe'yi şimdi başlat"; Flags: nowait postinstall skipifsilent
