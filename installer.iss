[Setup]
AppName=Afyaqaan
AppVersion=2.1
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\Afyaqaan.exe
DefaultDirName={localappdata}\Programs\Afyaqaan
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputBaseFilename=Afyaqaan-Setup
Compression=lzma2/fast
SolidCompression=no

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal\model"

[Files]
Source: "dist\Afyaqaan\*"; DestDir: "{app}"; Flags: recursesubdirs

[Icons]
Name: "{autoprograms}\Afyaqaan"; Filename: "{app}\Afyaqaan.exe"
Name: "{autodesktop}\Afyaqaan"; Filename: "{app}\Afyaqaan.exe"
