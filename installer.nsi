; NSIS installer for the KiCad MCP server (packs the PyInstaller output in dist\kicad-mcp\).
;
; Build after PyInstaller, in the repo folder:
;   "C:\Program Files (x86)\NSIS\makensis.exe" /DVERSION=0.1.0 installer.nsi
; Output: dist\kicad-mcp-setup-<VERSION>.exe
;
; Per-user install (no admin): the server writes kicad-mcp.json, data\ and rag_cache\ next to
; the exe, so the folder must be writable. Updates and uninstall keep these user files.

Unicode True
!include "MUI2.nsh"
!include "LogicLib.nsh"
!include "FileFunc.nsh"

!ifndef VERSION
  !define VERSION "0.1.0"
!endif
!define APP "KiCad MCP"
!define UNINST_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\kicad-mcp"

Name "${APP} ${VERSION}"
OutFile "dist\kicad-mcp-setup-${VERSION}.exe"
InstallDir "$LOCALAPPDATA\Programs\kicad-mcp"
InstallDirRegKey HKCU "Software\kicad-mcp" "InstallDir"
RequestExecutionLevel user
SetCompressor /SOLID lzma

!define MUI_ABORTWARNING
!define MUI_WELCOMEPAGE_TEXT "This installs the ${APP} server ${VERSION} for KiCad projects.$\r$\n$\r$\nKiCad must be installed. Please close Claude Desktop, Claude Code, Cursor and VS Code before continuing, so the server files and client configs are not in use.$\r$\n$\r$\nClick Next to continue."
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Build the datasheet database now (takes several minutes, needs internet)"
!define MUI_FINISHPAGE_RUN_FUNCTION RunUpdateDb
!define MUI_FINISHPAGE_RUN_NOTCHECKED
!define MUI_FINISHPAGE_TEXT "${APP} is installed. Restart your AI assistant to load the server.$\r$\n$\r$\nThe datasheet database can also be built later from the start menu (KiCad MCP > Update datasheet database)."

Var ProjectsDir  ; KICAD_USER_DIR for a fresh kicad-mcp.json

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "LICENSE"
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
; second directory page: the KiCad projects folder (skipped on updates, see ProjectsPagePre)
!define MUI_PAGE_CUSTOMFUNCTION_PRE ProjectsPagePre
!define MUI_DIRECTORYPAGE_VARIABLE $ProjectsDir
!define MUI_PAGE_HEADER_TEXT "KiCad projects folder"
!define MUI_PAGE_HEADER_SUBTEXT "Where are your KiCad projects?"
!define MUI_DIRECTORYPAGE_TEXT_TOP "The server searches this folder and all its subfolders for KiCad projects. More folders can be added later in kicad-mcp.json (SEARCH_PATHS)."
!define MUI_DIRECTORYPAGE_TEXT_DESTINATION "Projects folder"
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

; register the server in one client via the exe (kicad_mcp/connect.py), no console window
!macro Connect CLIENT
  nsExec::ExecToLog '"$INSTDIR\kicad-mcp.exe" connect --client ${CLIENT}'
  Pop $0
  ${If} $0 != 0
    DetailPrint "Warning: could not register the server in ${CLIENT} (exit code $0)"
  ${EndIf}
!macroend

; a running kicad-mcp.exe (started by an AI client) locks itself and its DLLs, so files would be
; skipped silently: wait until the user closed it (opening the exe for writing fails while it runs)
!macro WaitUntilNotRunning
  ${If} ${FileExists} "$INSTDIR\kicad-mcp.exe"
    ${Do}
      ClearErrors
      FileOpen $0 "$INSTDIR\kicad-mcp.exe" a
      ${IfNot} ${Errors}
        FileClose $0
        ${Break}
      ${EndIf}
      MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION \
        "kicad-mcp.exe is still running.$\r$\nClose Claude Desktop, Claude Code, Cursor and VS Code, then click Retry." \
        /SD IDCANCEL IDRETRY +2
      Abort
    ${Loop}
  ${EndIf}
!macroend

Section "KiCad MCP server (required)" SecCore
  SectionIn RO
  !insertmacro WaitUntilNotRunning  ; update over a running server
  ; explicit list: never ship a kicad-mcp.json, data\ or rag_cache\ left in dist\ from testing
  SetOutPath "$INSTDIR"
  File "dist\kicad-mcp\kicad-mcp.exe"
  File "dist\kicad-mcp\update_db.bat"
  SetOutPath "$INSTDIR\_internal"
  File /r "dist\kicad-mcp\_internal\*"
  SetOutPath "$INSTDIR"

  ; fresh install only: write the chosen projects folder (Python writes the JSON, see config.cli)
  ${IfNot} ${FileExists} "$INSTDIR\kicad-mcp.json"
    nsExec::ExecToLog '"$INSTDIR\kicad-mcp.exe" config "KICAD_USER_DIR=$ProjectsDir"'
    Pop $0
  ${EndIf}

  WriteUninstaller "$INSTDIR\uninstall.exe"
  WriteRegStr HKCU "Software\kicad-mcp" "InstallDir" "$INSTDIR"

  CreateDirectory "$SMPROGRAMS\${APP}"
  CreateShortcut "$SMPROGRAMS\${APP}\Update datasheet database.lnk" "$INSTDIR\update_db.bat"
  CreateShortcut "$SMPROGRAMS\${APP}\Edit configuration.lnk" "$WINDIR\notepad.exe" '"$INSTDIR\kicad-mcp.json"'
  CreateShortcut "$SMPROGRAMS\${APP}\Uninstall ${APP}.lnk" "$INSTDIR\uninstall.exe"

  ; entry in Windows "Apps"
  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayName" "${APP}"
  WriteRegStr HKCU "${UNINST_KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINST_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINST_KEY}" "UninstallString" '"$INSTDIR\uninstall.exe"'
  WriteRegStr HKCU "${UNINST_KEY}" "QuietUninstallString" '"$INSTDIR\uninstall.exe" /S'
  WriteRegDWORD HKCU "${UNINST_KEY}" "EstimatedSize" $0
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINST_KEY}" "NoRepair" 1
SectionEnd

SectionGroup /e "Register in AI assistants"
  Section "Claude Desktop" SecDesktop
    !insertmacro Connect claude-desktop
  SectionEnd
  Section "Claude Code" SecCode
    !insertmacro Connect claude-code
  SectionEnd
  Section "Cursor" SecCursor
    !insertmacro Connect cursor
  SectionEnd
  Section "VS Code" SecVSCode
    !insertmacro Connect vscode
  SectionEnd
SectionGroupEnd

; preselect only the assistants that are installed; suggest a projects folder (same order as config.py)
Function .onInit
  ${If} ${FileExists} "$DOCUMENTS\KiCad\*.*"
    StrCpy $ProjectsDir "$DOCUMENTS\KiCad"
  ${ElseIf} ${FileExists} "$PROFILE\KiCad\*.*"
    StrCpy $ProjectsDir "$PROFILE\KiCad"
  ${Else}
    StrCpy $ProjectsDir "$DOCUMENTS\KiCad"
  ${EndIf}

  ${IfNot} ${FileExists} "$APPDATA\Claude\*.*"
    FindFirst $0 $1 "$LOCALAPPDATA\Packages\Claude_*"  ; Microsoft Store variant
    FindClose $0
    ${If} $1 == ""
      !insertmacro UnselectSection ${SecDesktop}
    ${EndIf}
  ${EndIf}
  ${IfNot} ${FileExists} "$PROFILE\.claude\*.*"
    !insertmacro UnselectSection ${SecCode}
  ${EndIf}
  ${IfNot} ${FileExists} "$PROFILE\.cursor\*.*"
    !insertmacro UnselectSection ${SecCursor}
  ${EndIf}
  ${IfNot} ${FileExists} "$APPDATA\Code\User\*.*"
    !insertmacro UnselectSection ${SecVSCode}
  ${EndIf}
FunctionEnd

Function ProjectsPagePre
  ${If} ${FileExists} "$INSTDIR\kicad-mcp.json"
    Abort  ; update: the existing configuration is kept, so skip this page
  ${EndIf}
FunctionEnd

Function RunUpdateDb
  ExecShell "" "$INSTDIR\update_db.bat"
FunctionEnd

Section "Uninstall"
  !insertmacro WaitUntilNotRunning
  nsExec::ExecToLog '"$INSTDIR\kicad-mcp.exe" disconnect'
  Pop $0

  Delete "$INSTDIR\kicad-mcp.exe"
  Delete "$INSTDIR\update_db.bat"
  Delete "$INSTDIR\uninstall.exe"
  RMDir /r "$INSTDIR\_internal"

  ; user files: kept unless the user explicitly says yes (silent uninstall keeps them)
  MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 \
    "Also delete the configuration (kicad-mcp.json) and the datasheet database (data, rag_cache)?" \
    /SD IDNO IDNO keep_user_files
    Delete "$INSTDIR\kicad-mcp.json"
    RMDir /r "$INSTDIR\data"
    RMDir /r "$INSTDIR\rag_cache"
  keep_user_files:
  RMDir "$INSTDIR"  ; only removed when empty

  RMDir /r "$SMPROGRAMS\${APP}"
  DeleteRegKey HKCU "${UNINST_KEY}"
  DeleteRegKey HKCU "Software\kicad-mcp"
SectionEnd
