# Drags the tile onto a plain Windows drop target with real mouse input:
# drop, cancel with Esc, then drop again. FL Studio itself is tested by hand.
param([string]$Exe, [string]$OutDir, [switch]$DropTarget)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
$dropLog = Join-Path $OutDir 'drops.txt'

if ($DropTarget) {
    $form = New-Object Windows.Forms.Form -Property @{
        Text = 'Drop target'; StartPosition = 'Manual'; Left = 560; Top = 40
        Width = 400; Height = 360; AllowDrop = $true; TopMost = $true
    }
    $form.Add_DragEnter({ $_.Effect = 'Copy' })
    $form.Add_DragDrop({ $_.Data.GetData('FileDrop') | Add-Content $dropLog })
    [void]$form.ShowDialog()
    exit
}

Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class Native {
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, int x, int y, uint data, UIntPtr extra);
    [DllImport("user32.dll")] public static extern void keybd_event(byte key, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr window, int x, int y, int width, int height, bool repaint);
}
'@

function Move-Mouse([int]$FromX, [int]$ToX, [int]$Y) {
    foreach ($step in 0..20) {
        [Windows.Forms.Cursor]::Position = New-Object Drawing.Point ([int]($FromX + ($ToX - $FromX) * $step / 20)), $Y
        # A zero-length move makes Windows report the new position as mouse input.
        [Native]::mouse_event(0x0001, 0, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 40
    }
}

function Invoke-TileDrag([switch]$Cancel) {
    [Windows.Forms.Cursor]::Position = New-Object Drawing.Point 200, 120
    Start-Sleep -Milliseconds 300
    [Native]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    Move-Mouse 200 740 120
    Start-Sleep -Milliseconds 500
    if ($Cancel) {
        [Native]::keybd_event(0x1B, 0, 0, [UIntPtr]::Zero)
        [Native]::keybd_event(0x1B, 0, 2, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 500
    }
    [Native]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Seconds 1
}

function Save-Screenshot([string]$Name) {
    $area = [Windows.Forms.SystemInformation]::VirtualScreen
    $bitmap = New-Object Drawing.Bitmap $area.Width, $area.Height
    [Drawing.Graphics]::FromImage($bitmap).CopyFromScreen($area.Location, [Drawing.Point]::Empty, $area.Size)
    $bitmap.Save((Join-Path $OutDir $Name))
}

New-Item -ItemType Directory -Force $OutDir | Out-Null
$app = Start-Process $Exe -PassThru
$target = Start-Process powershell -PassThru -ArgumentList '-STA', '-ExecutionPolicy', 'Bypass', '-File', $PSCommandPath, '-OutDir', $OutDir, '-DropTarget'
try {
    Start-Sleep -Seconds 12
    $app.Refresh()
    if ($app.HasExited) { throw "The app exited with code $($app.ExitCode)" }
    [void][Native]::MoveWindow($app.MainWindowHandle, 40, 40, 440, 400, $true)
    Start-Sleep -Seconds 1

    Invoke-TileDrag
    Invoke-TileDrag -Cancel
    Invoke-TileDrag
    Save-Screenshot 'after-drags.png'

    $app.Refresh()
    if ($app.HasExited -or -not $app.Responding) { throw 'The app stopped responding' }
    $drops = @(Get-Content $dropLog -ErrorAction SilentlyContinue)
    Write-Host "Dropped files: $($drops -join ', ')"
    if ($drops.Count -ne 2) { throw "Expected 2 drops, got $($drops.Count)" }
    foreach ($file in $drops) {
        if ((Get-FileHash $file).Hash -ne (Get-FileHash "$PSScriptRoot/assets/drag-test.wav").Hash) {
            throw "$file is not the test WAV"
        }
    }
} finally {
    $app, $target | Where-Object { -not $_.HasExited } | Stop-Process
}
