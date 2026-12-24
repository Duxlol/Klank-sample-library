; Extra steps for the installer that Tauri makes. The person's library is in "data", beside the
; program, and nothing here touches it unless they ask for that while uninstalling.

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
        Abort "Sample Library is still running. Close it and try again."
      ${EndIf}
      Sleep 500
    ${Loop}
    RMDir /r "$INSTDIR\backend"
  ${EndIf}
!macroend

!macro NSIS_HOOK_PREINSTALL
  !insertmacro REMOVE_BACKEND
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
