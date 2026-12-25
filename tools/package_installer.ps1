# Makes "dist/installer/Sample Library Setup.exe" from the app in "dist/Sample Library". Run it with
# `just installer`, after `just package`.
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location "$PSScriptRoot/.."

$release = 'frontend/src-tauri/target/release'
# Tauri packs the program from here. The same name as in the zip lets the installer replace that app.
Copy-Item 'dist/Sample Library/Sample Library.exe' $release

if (Test-Path "$release/bundle") { Remove-Item -Recurse "$release/bundle" }
Push-Location frontend
# Without the option, Tauri would change the program, and it would differ from the one in the zip.
npx tauri bundle --bundles nsis --config src-tauri/tauri.installer.conf.json --no-binary-patching
Pop-Location

New-Item -ItemType Directory -Force dist/installer | Out-Null
Copy-Item "$release/bundle/nsis/*.exe" 'dist/installer/Sample Library Setup.exe'
