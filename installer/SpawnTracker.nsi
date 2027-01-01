Unicode true
!include "MUI2.nsh"

!define APP_VERSION "1.0.0"

!ifndef OUTPUT
  !error "OUTPUT must be supplied when compiling the installer"
!endif
!ifndef PAYLOAD_URL
  !error "PAYLOAD_URL must be supplied when compiling the installer"
!endif
!ifndef PAYLOAD_SHA256
  !error "PAYLOAD_SHA256 must be supplied when compiling the installer"
!endif

Name "SpawnTracker ${APP_VERSION}"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\SpawnTracker"
InstallDirRegKey HKCU "Software\SpawnTracker" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma
ShowInstDetails show
ShowUnInstDetails show
BrandingText "Developed by Fruce"
Caption "SpawnTracker Setup"
VIProductVersion "1.0.0.0"
VIAddVersionKey "ProductName" "SpawnTracker"
VIAddVersionKey "ProductVersion" "${APP_VERSION}"
VIAddVersionKey "CompanyName" "Fruce"
VIAddVersionKey "FileDescription" "SpawnTracker Setup"
VIAddVersionKey "FileVersion" "${APP_VERSION}"

!define MUI_ABORTWARNING
!define MUI_ICON "${__FILEDIR__}\..\src\assets\logo.ico"
!define MUI_UNICON "${__FILEDIR__}\..\src\assets\logo.ico"
!define MUI_WELCOMEPAGE_TEXT "The wizard will install SpawnTracker on this computer.$\r$\n$\r$\nDeveloped by Fruce."

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "English"

Function un.onInit
  MessageBox MB_ICONEXCLAMATION|MB_YESNO|MB_DEFBUTTON2 "All SpawnTracker files, recordings, and settings will be permanently deleted. Do you want to continue?" IDYES continue_uninstall
  Abort
continue_uninstall:
FunctionEnd

Function .onInit
  ReadEnvStr $0 "LOCALAPPDATA"
  StrCmp $0 "" 0 +2
    Abort "LOCALAPPDATA is not available. SpawnTracker could not choose a safe installation folder."
  StrCpy $INSTDIR "$0\Programs\SpawnTracker"
FunctionEnd

Function .onVerifyInstDir
  ReadEnvStr $0 "LOCALAPPDATA"
  StrCpy $1 "$0\SpawnTracker"
  GetFullPathName $2 "$INSTDIR"
  GetFullPathName $3 "$1"
  StrCmp $2 $3 invalid

  ; Reject an install directory inside the persistent data directory.
  StrLen $4 $3
  StrCpy $5 $2 $4
  StrCmp $5 $3 0 check_parent
  StrCpy $5 $2 1 $4
  StrCmp $5 "\" invalid

check_parent:
  ; Reject an install directory that contains the persistent data directory.
  StrLen $4 $2
  StrCpy $5 $3 $4
  StrCmp $5 $2 0 safe
  StrCpy $5 $3 1 $4
  StrCmp $5 "\" invalid

safe:
  Return
invalid:
  MessageBox MB_ICONSTOP|MB_OK "Choose an installation folder separate from $1. That folder stores your recordings and must be preserved."
  Abort
FunctionEnd

Section "SpawnTracker (required)" SEC_APP
  SectionIn RO
  SetOutPath "$PLUGINSDIR"
  File "${__FILEDIR__}\install-payload.ps1"
  nsExec::ExecToLog '"$SYSDIR\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "$PLUGINSDIR\install-payload.ps1" -PayloadUrl "${PAYLOAD_URL}" -ExpectedSha256 "${PAYLOAD_SHA256}" -InstallDir "$INSTDIR"'
  Pop $0
  StrCmp $0 "0" install_complete
    MessageBox MB_ICONSTOP|MB_OK "SpawnTracker could not be installed. The download may have failed or failed SHA-256 verification. Details are shown above."
    Abort
install_complete:
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateDirectory "$SMPROGRAMS\SpawnTracker"
  CreateShortcut "$SMPROGRAMS\SpawnTracker\SpawnTracker.lnk" "$INSTDIR\SpawnTracker.exe" "" "$INSTDIR\SpawnTracker.exe" 0 SW_SHOWNORMAL "" "Launch SpawnTracker"
  WriteRegStr HKCU "Software\SpawnTracker" "InstallDir" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SpawnTracker" "DisplayName" "SpawnTracker"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SpawnTracker" "DisplayVersion" "${APP_VERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SpawnTracker" "Publisher" "Fruce"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SpawnTracker" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SpawnTracker" "DisplayIcon" "$\"$INSTDIR\SpawnTracker.exe$\""
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SpawnTracker" "UninstallString" "$\"$INSTDIR\Uninstall.exe$\""
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SpawnTracker" "NoModify" 1
  WriteRegDWORD HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SpawnTracker" "NoRepair" 1
SectionEnd

Section /o "Desktop shortcut" SEC_DESKTOP
  CreateShortcut "$DESKTOP\SpawnTracker.lnk" "$INSTDIR\SpawnTracker.exe" "" "$INSTDIR\SpawnTracker.exe" 0 SW_SHOWNORMAL "" "Launch SpawnTracker"
SectionEnd

Section "Uninstall"
  Delete "$DESKTOP\SpawnTracker.lnk"
  Delete "$SMPROGRAMS\SpawnTracker\SpawnTracker.lnk"
  RMDir "$SMPROGRAMS\SpawnTracker"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SpawnTracker"
  DeleteRegKey HKCU "Software\SpawnTracker"
  ReadEnvStr $0 "LOCALAPPDATA"
  StrCmp $0 "" skip_recordings
  RMDir /r "$0\SpawnTracker"
skip_recordings:
  RMDir /r "$INSTDIR"
SectionEnd
