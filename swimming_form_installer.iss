; swimming_form_installer.iss
; Inno Setup script — download Inno Setup from https://jrsoftware.org/isinfo.php
; Compile with: iscc swimming_form_installer.iss

#define AppName      "Swimming Form Automation"
#define AppVersion   "1.0.0"
#define AppPublisher "Miguel Amézquita"
#define AppExeName   "SwimmingFormAutomation.exe"
#define AppFolder    "SwimmingFormAutomation"

[Setup]
AppId={{A1B2C3D4-E5F6-7890-ABCD-EF1234567890}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL=https://github.com/amezquitam/swimming-form-automation
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
OutputDir=installer
OutputBaseFilename=SwimmingFormAutomation_Setup_v{#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64

; Minimum Windows version: Windows 10
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon";   Description: "Create a desktop shortcut";     GroupDescription: "Additional icons:"; Flags: unchecked
Name: "startupicon";   Description: "Run automatically at startup";   GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
; Main app — all files from the PyInstaller dist folder
Source: "dist\{#AppFolder}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; .env.example so the user knows what to configure
Source: ".env.example"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Start menu
Name: "{group}\{#AppName}";          Filename: "{app}\{#AppExeName}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"

; Desktop shortcut (optional)
Name: "{autodesktop}\{#AppName}";    Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

; Startup (optional)
Name: "{userstartup}\{#AppName}";    Filename: "{app}\{#AppExeName}"; Tasks: startupicon

[Run]
; Open .env file after install so user can configure it
Filename: "notepad.exe"; \
    Parameters: "{app}\.env.example"; \
    Description: "Open configuration file"; \
    Flags: postinstall skipifsilent unchecked

; Launch the app after install
Filename: "{app}\{#AppExeName}"; \
    Description: "Launch {#AppName}"; \
    Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Clean up generated files on uninstall
Type: files;     Name: "{app}\user_data.json"
Type: filesandordirs; Name: "{app}\logs"
