#define MyAppName "Nizex Launcher"
#ifndef MyAppVersion
  #define MyAppVersion "1.0.0"
#endif
#define MyAppExe "NizexLauncher.exe"

[Setup]
AppId={{B7C4F2A1-5E3D-4C9A-9A57-2D6F0B1E7A11}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Nizex
DefaultDirName={autopf}\Nizex Launcher
DefaultGroupName=Nizex Launcher
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=Output
OutputBaseFilename=NizexLauncherSetup
SetupIconFile=nizex.ico
UninstallDisplayIcon={app}\{#MyAppExe}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "ukrainian"; MessagesFile: "compiler:Languages\Ukrainian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\NizexLauncher\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "client\*"; DestDir: "{app}\client"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{autoprograms}\Nizex Launcher"; Filename: "{app}\{#MyAppExe}"
Name: "{autodesktop}\Nizex Launcher"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExe}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
; после тихого обновления из самого лаунчера — запускаем его снова
Filename: "{app}\{#MyAppExe}"; Flags: nowait runasoriginaluser skipifnotsilent
