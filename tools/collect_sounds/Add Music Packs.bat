@echo off
title Add Music Packs
if not exist "%~dp0program\python.exe" (
    echo Unzip the whole folder first, then start this file from there.
    pause
    exit /b 1
)
"%~dp0program\python.exe" -m collect --folder "%~dp0Collected Sounds" --music-packs --no-pause
if errorlevel 1 (
    echo.
    echo Nothing was uploaded, because not everything was collected and tagged.
    pause
    exit /b 1
)
"%~dp0program\python.exe" -m publish --folder "%~dp0Collected Sounds" --upload
