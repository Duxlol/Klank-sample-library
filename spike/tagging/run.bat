@echo off
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"

where uv >nul 2>nul || powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
uv run --locked python tag_test.py
set RESULT=%ERRORLEVEL%

if %RESULT%==0 (echo Done. Send back report.md from this folder.) else (echo The test stopped early. Send a screenshot of this window.)
if not defined CI pause
exit /b %RESULT%
