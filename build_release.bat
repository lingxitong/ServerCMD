@echo off
chcp 65001 >nul
setlocal EnableExtensions
cd /d "%~dp0"

set PY=C:\Users\Administrator\anaconda3\python.exe
if not exist "%PY%" set PY=python

echo [1/4] Install PyInstaller...
"%PY%" -m pip install -q -U pyinstaller
if errorlevel 1 goto :fail

echo [2/4] Clean old build...
if exist dist\ServerCMD rmdir /s /q dist\ServerCMD
if exist build\ServerCMD rmdir /s /q build\ServerCMD
if not exist release mkdir release

echo [3/4] PyInstaller build (onedir)...
"%PY%" -m PyInstaller --noconfirm --clean ServerCMD.spec
if errorlevel 1 goto :fail

echo [3b] Portable zip...
"%PY%" -c "import shutil; from pathlib import Path; shutil.make_archive(str(Path('release')/'ServerCMD-Portable-0.1.0'), 'zip', 'dist', 'ServerCMD'); print('zip ok')"

echo [4/4] Inno Setup installer (optional)...
set "ISCC="
if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"

if defined ISCC (
  "%ISCC%" "installer\ServerCMD.iss"
  if errorlevel 1 echo WARNING: Inno Setup compile failed.
) else (
  echo Inno Setup not found. Trying winget install...
  winget install --id JRSoftware.InnoSetup -e --accept-package-agreements --accept-source-agreements
  if exist "%LocalAppData%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LocalAppData%\Programs\Inno Setup 6\ISCC.exe"
  if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
  if defined ISCC (
    "%ISCC%" "installer\ServerCMD.iss"
  ) else (
    echo NOTE: Portable zip is ready. Install Inno Setup to also build Setup.exe
  )
)

echo.
echo ===== DONE =====
dir /b release
echo.
echo Distribute: release\ServerCMD-Setup-0.1.0.exe  (or Portable zip)
echo Installer does NOT include your servers/passwords.
goto :eof

:fail
echo BUILD FAILED
exit /b 1
