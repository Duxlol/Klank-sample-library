# Makes this PC look like one without Microsoft's Visual C++ files, then checks that the app's
# Python part works with the files it brings along. Run on a throwaway machine, as administrator.
param([string]$AppFolder, [string]$SoundFolder)
$ErrorActionPreference = 'Stop'

$python = "$AppFolder/backend/python.exe"
# The files ending in _clr0400 are part of Windows itself, which PowerShell needs.
$files = Get-ChildItem "$env:SystemRoot/System32/*140*.dll" |
    Where-Object { $_.Name -match '^(concrt|msvcp|vccorlib|vcruntime)140' -and $_.Name -notmatch '_clr0400' }
foreach ($file in $files) {
    # Windows protects this folder, even from administrators, until they own the file.
    takeown /F $file.FullName /A | Out-Null
    icacls $file.FullName /grant '*S-1-5-32-544:F' | Out-Null
    # A file in use can be renamed, but not deleted.
    Rename-Item $file.FullName "$($file.Name).hidden"
    Write-Host "Hid $($file.Name)"
}

# Without this, a file left somewhere else on the machine would make the real check meaningless.
Rename-Item "$AppFolder/backend/msvcp140.dll" 'msvcp140.dll.hidden'
& $python -c 'import onnxruntime' 2>&1 | Out-Host
if ($LASTEXITCODE -eq 0) { throw 'The AI engine started without msvcp140.dll, so this check proves nothing' }
Rename-Item "$AppFolder/backend/msvcp140.dll.hidden" 'msvcp140.dll'
Write-Host 'ok: the AI engine does not start without the Visual C++ files'

# Without UTF-8, Python cannot print sound names in other alphabets here.
& $python -X utf8 "$PSScriptRoot/analyze.py" $SoundFolder
if ($LASTEXITCODE -ne 0) { throw 'The app could not analyze sounds with its own Visual C++ files' }
