Unicode true
!ifndef BUILD
 !define BUILD "dist"
!endif
!ifdef ISOLATED
 SilentInstall silent
 SilentUnInstall silent
 SetCompress off
 InstallDir "${BUILD}\isolated"
!else
InstallDir "$LOCALAPPDATA\Programs\SzLLM-Wiki-Desktop"
!endif
RequestExecutionLevel user
Name "SzLLM-Wiki Desktop"
OutFile "${BUILD}\SzLLM-Wiki-Desktop-x64.exe"
Icon "..\图标\SzLLM-Wiki.ico"
SetCompressor /FINAL zlib
Page instfiles
Section
 IfFileExists "$INSTDIR\runtime\bin\electron.exe" 0 ready
 ClearErrors
 FileOpen $1 "$INSTDIR\runtime\bin\electron.exe" a
 IfErrors busy
 FileClose $1
 Goto ready
 busy:
 MessageBox MB_OK "请先退出 SzLLM-Wiki Desktop 再安装。" /SD IDOK
 Abort
 ready:
 IfFileExists "$INSTDIR\desktop\electron\wiki.cjs" 0 +2
 StrCpy $0 "upgrade"
 SetOutPath "$INSTDIR"
 File /r "${BUILD}\win64\*"
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 StrCmp $0 "upgrade" 0 migrated
 !include "${BUILD}\obsolete.nsh"
 migrated:
!ifndef ISOLATED
 CreateShortcut "$DESKTOP\SzLLM-Wiki Desktop.lnk" "$INSTDIR\runtime\bin\electron.exe" '"$INSTDIR\desktop\electron\wiki.cjs"' "$INSTDIR\skill\图标\SzLLM-Wiki.ico"
 CreateShortcut "$SMPROGRAMS\SzLLM-Wiki Desktop.lnk" "$INSTDIR\runtime\bin\electron.exe" '"$INSTDIR\desktop\electron\wiki.cjs"' "$INSTDIR\skill\图标\SzLLM-Wiki.ico"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SzLLMWikiDesktop" "DisplayName" "SzLLM-Wiki Desktop"
 WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SzLLMWikiDesktop" "UninstallString" '"$INSTDIR\Uninstall.exe"'
!endif
SectionEnd
Section "Uninstall"
!ifndef ISOLATED
 Delete "$DESKTOP\SzLLM-Wiki Desktop.lnk"
 Delete "$SMPROGRAMS\SzLLM-Wiki Desktop.lnk"
!endif
 !include "${BUILD}\uninstall.nsh"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
!ifndef ISOLATED
 DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\SzLLMWikiDesktop"
!endif
SectionEnd
