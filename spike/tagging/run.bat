@echo off
setlocal
cd /d "%~dp0"

rem Keep every download in this folder, so deleting the folder removes it all.
set "FILES=%~dp0files"
set "TEMP=%FILES%\temp"
set "TMP=%FILES%\temp"
set "UV_UNMANAGED_INSTALL=%FILES%\uv"
set "UV_CACHE_DIR=%FILES%\cache"
set "UV_PYTHON_INSTALL_DIR=%FILES%\python"
set "UV_PYTHON_PREFERENCE=only-managed"
set "UV_PYTHON_INSTALL_BIN=0"
set "UV_PYTHON_INSTALL_REGISTRY=0"
set "HF_HOME=%FILES%\models"
if not exist "%TEMP%" mkdir "%TEMP%"

if not exist "%FILES%\uv\uv.exe" powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
"%FILES%\uv\uv.exe" run --locked python tag_test.py
set RESULT=%ERRORLEVEL%

if %RESULT%==0 (echo Done. Send back report.md from this folder.) else (echo The test stopped early. Send a screenshot of this window.)
if not defined CI pause
exit /b %RESULT%
