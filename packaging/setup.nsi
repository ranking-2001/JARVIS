Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"
Name "JARVIS 11 · Edición local de prueba"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\JarvisShadelight10"
SetCompressor /SOLID lzma
CRCCheck force
!define Unkey "Software\Microsoft\Windows\CurrentVersion\Uninstall\JarvisShadelight10"
!define MUI_WELCOMEPAGE_TITLE "JARVIS 11 · Instalación o reparación"
!define MUI_WELCOMEPAGE_TEXT "Versión de prueba para uso personal no comercial. Cierra el HUD antes de reparar. El instalador conserva la edición anterior y tus perfiles. Al finalizar se abrirá el asistente de dependencias. La inteligencia necesita un motor y un modelo locales."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_LICENSE "../LICENSE"
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION Configure
!define MUI_FINISHPAGE_RUN_TEXT "Preparar las dependencias de JARVIS 11"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Spanish"
Var PythonDir
!macro TryPython path
  StrCpy $PythonDir "${path}"
  StrCmp $PythonDir "" +7
  IfFileExists "$PythonDir\pythonw.exe" 0 +6
  nsExec::ExecToStack '"$PythonDir\python.exe" -I -c "import sys,struct,tkinter,ensurepip;sys.exit(0 if sys.version_info[:2] in ((3,11),(3,12)) and struct.calcsize(chr(80))==8 else 1)"'
  Pop $0
  Pop $1
  StrCmp $0 0 found
  Nop
!macroend
Function FindPython
  SetRegView 64
  ReadRegStr $2 HKCU "Software\Python\PythonCore\3.12\InstallPath" ""
  !insertmacro TryPython "$2"
  ReadRegStr $2 HKLM "Software\Python\PythonCore\3.12\InstallPath" ""
  !insertmacro TryPython "$2"
  !insertmacro TryPython "$LOCALAPPDATA\Programs\Python\Python312"
  ReadRegStr $2 HKCU "Software\Python\PythonCore\3.11\InstallPath" ""
  !insertmacro TryPython "$2"
  ReadRegStr $2 HKLM "Software\Python\PythonCore\3.11\InstallPath" ""
  !insertmacro TryPython "$2"
  !insertmacro TryPython "$LOCALAPPDATA\Programs\Python\Python311"
  StrCpy $PythonDir ""
  found:
FunctionEnd
Function Configure
  SetOutPath "$INSTDIR"
  Exec '"$PythonDir\pythonw.exe" "$INSTDIR\INSTALAR_JARVIS.pyw"'
FunctionEnd
Section
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "Se requiere Windows de 64 bits."
    Abort
  ${EndIf}
  Call FindPython
  StrCmp $PythonDir "" 0 install
  IfSilent missing
  MessageBox MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2 "No se encontró Python 3.11/3.12 x64 con Tk. ¿Instalar Python 3.12 gratuito para tu usuario mediante WinGet?" IDYES download
  Abort
  download:
    nsExec::ExecToLog '"$LOCALAPPDATA\Microsoft\WindowsApps\winget.exe" install --exact --id Python.Python.3.12 --source winget --scope user --architecture x64 --interactive'
    Pop $0
    Call FindPython
    StrCmp $PythonDir "" 0 install
    missing:
    MessageBox MB_ICONSTOP "Instala Python 3.12 x64 con Tk y pip desde python.org y vuelve a abrir el instalador." /SD IDOK
    Abort
  install:
    SetRegView 64
    SetOverwrite on
    !include "${STAGE}/install.nsh"
    SetOutPath "$INSTDIR"
    ClearErrors
    WriteUninstaller "$INSTDIR\Desinstalar.exe"
    CreateShortcut "$DESKTOP\JARVIS 11.lnk" "$PythonDir\pythonw.exe" '"$INSTDIR\ACTUALIZAR_JARVIS.pyw"'
    CreateShortcut "$SMPROGRAMS\JARVIS 11.lnk" "$PythonDir\pythonw.exe" '"$INSTDIR\ACTUALIZAR_JARVIS.pyw"'
    WriteRegStr HKCU "${Unkey}" "DisplayName" "JARVIS 11 · Prueba local"
    WriteRegStr HKCU "${Unkey}" "UninstallString" '"$INSTDIR\Desinstalar.exe"'
    IfErrors 0 done
    MessageBox MB_ICONSTOP "Registro incompleto. Revisa permisos y vuelve a instalar." /SD IDOK
    Abort
  done:
SectionEnd
Section "Uninstall"
  SetRegView 64
  DeleteRegKey HKCU "${Unkey}"
  DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "JarvisShadelight10Center"
  Delete "$DESKTOP\JARVIS 10.lnk"
  Delete "$DESKTOP\JARVIS 11.lnk"
  Delete "$DESKTOP\JARVIS 10 - Centro de control.lnk"
  Delete "$DESKTOP\JARVIS 11 - Centro de control.lnk"
  Delete "$SMPROGRAMS\JARVIS 10.lnk"
  Delete "$SMPROGRAMS\JARVIS 11.lnk"
  !include "${STAGE}/remove.nsh"
  Delete "$INSTDIR\Desinstalar.exe"
  RMDir "$INSTDIR"
  MessageBox MB_OK "Se conservan los perfiles, el entorno Python, registros y copias de seguridad de JARVIS 11." /SD IDOK
SectionEnd
