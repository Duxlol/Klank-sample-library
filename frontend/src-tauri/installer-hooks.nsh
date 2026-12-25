; Extra steps for the installer that Tauri makes. The person's library is in "data", beside the
; program, and nothing here touches it unless they ask for that while uninstalling.

; The app's name until version 0.1.0. Windows takes a new name for another app, so without the steps
; below the old one would stay beside it.
!define OLD_NAME "Sample Library"
!define OLD_FOLDER_KEY "Software\${OLD_NAME}\${OLD_NAME}"

; Suggests the folder of the old app, because the person's library is in there.
!define MUI_CUSTOMFUNCTION_GUIINIT SuggestOldFolder
Function SuggestOldFolder
  ReadRegStr $R0 HKCU "Software\Klank\Klank" ""
  ReadRegStr $R1 HKCU "${OLD_FOLDER_KEY}" ""
  ${If} $R0 == ""
  ${AndIf} $R1 != ""
  ${AndIf} $INSTDIR == "$LOCALAPPDATA\Klank"
    StrCpy $INSTDIR $R1
  ${EndIf}
FunctionEnd

!macro REPLACE_OLD_NAME
  ${If} ${FileExists} "$INSTDIR\${OLD_NAME}.exe"
    ; Tauri's own steps delete the program with this name, and point its shortcuts to the new one.
    WriteRegStr HKCU "${UNINSTKEY}" "MainBinaryName" "${OLD_NAME}.exe"
  ${EndIf}

  ; The old app can also be installed in another folder, and then it stays as it is.
  ReadRegStr $R0 HKCU "${OLD_FOLDER_KEY}" ""
  ${If} $R0 == $INSTDIR
    Rename "$SMPROGRAMS\${OLD_NAME}.lnk" "$SMPROGRAMS\${PRODUCTNAME}.lnk"
    Rename "$DESKTOP\${OLD_NAME}.lnk" "$DESKTOP\${PRODUCTNAME}.lnk"
    DeleteRegKey HKCU "${WINDOWSUNINSTKEY}\${OLD_NAME}"
    DeleteRegKey HKCU "${OLD_FOLDER_KEY}"
    DeleteRegKey /ifempty HKCU "Software\${OLD_NAME}"
    ; The person may have deleted a shortcut, which is fine.
    ClearErrors
  ${EndIf}
!macroend

; Removes the old Python part completely, because files left over from an older version could be
; loaded by the new one. Python also adds files that the uninstaller does not know about.
!macro REMOVE_BACKEND
  !insertmacro CheckIfAppIsRunning "$INSTDIR\${MAINBINARYNAME}.exe" "${PRODUCTNAME}"

  ; The person can pick any folder, so only delete a "backend" that is certainly ours.
  ${If} ${FileExists} "$INSTDIR\backend\python313._pth"
    ; The backend closes shortly after the window. Windows refuses to delete a running program.
    StrCpy $R0 0
    ${Do}
      Delete "$INSTDIR\backend\python.exe"
      ${IfNot} ${FileExists} "$INSTDIR\backend\python.exe"
        ${ExitDo}
      ${EndIf}
      IntOp $R0 $R0 + 1
      ${If} $R0 > 40
        SetErrorLevel 2
        Abort "Klank is still running. Close it and try again."
      ${EndIf}
      Sleep 500
    ${Loop}
    RMDir /r "$INSTDIR\backend"
  ${EndIf}
!macroend

!macro NSIS_HOOK_PREINSTALL
  !insertmacro CheckIfAppIsRunning "$INSTDIR\${OLD_NAME}.exe" "${OLD_NAME}"
  !insertmacro REMOVE_BACKEND
  !insertmacro REPLACE_OLD_NAME
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  !insertmacro REMOVE_BACKEND
!macroend

!macro NSIS_HOOK_POSTUNINSTALL
  ; "Delete the application data" only knows the usual Windows folders, which the app does not use.
  ${If} $DeleteAppDataCheckboxState = 1
  ${AndIf} $UpdateMode <> 1
  ${AndIf} ${FileExists} "$INSTDIR\data\library.db"
    RMDir /r "$INSTDIR\data"
    RMDir "$INSTDIR"
  ${EndIf}
!macroend
