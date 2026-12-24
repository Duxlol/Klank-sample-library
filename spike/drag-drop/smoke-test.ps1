# Drags the tile onto a plain Windows drop target with real mouse input:
# drop, cancel with Esc, then drop again. FL Studio itself is tested by hand.
# The drop target also has its own drag source, as a control for the Esc check.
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
    $source = New-Object Windows.Forms.Label -Property @{
        Text = 'Control source'; Dock = 'Bottom'; Height = 80; BackColor = 'LightBlue'
    }
    $source.Add_MouseDown({
        $data = New-Object Windows.Forms.DataObject 'FileDrop', ([string[]]@('control'))
        [void]$source.DoDragDrop($data, 'Copy')
    })
    $form.Controls.Add($source)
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

function Move-Mouse([int]$FromX, [int]$FromY, [int]$ToX, [int]$ToY) {
    foreach ($step in 0..20) {
        $x = [int]($FromX + ($ToX - $FromX) * $step / 20)
        $y = [int]($FromY + ($ToY - $FromY) * $step / 20)
        [Windows.Forms.Cursor]::Position = New-Object Drawing.Point $x, $y
        # A zero-length move makes Windows report the new position as mouse input.
        [Native]::mouse_event(0x0001, 0, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 40
    }
}

# Drags from a point onto the drop target and returns how many files landed.
function Invoke-Drag([int]$FromX, [int]$FromY, [switch]$Cancel) {
    $before = @(Get-Content $dropLog -ErrorAction SilentlyContinue).Count
    [Windows.Forms.Cursor]::Position = New-Object Drawing.Point $FromX, $FromY
    Start-Sleep -Milliseconds 300
    [Native]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    Move-Mouse $FromX $FromY 740 120
    Start-Sleep -Milliseconds 500
    if ($Cancel) {
        [Native]::keybd_event(0x1B, 1, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 100
        [Native]::keybd_event(0x1B, 1, 2, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 500
    }
    [Native]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Seconds 1
    @(Get-Content $dropLog -ErrorAction SilentlyContinue).Count - $before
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

    $first = Invoke-Drag 200 120
    $escaped = Invoke-Drag 200 120 -Cancel
    $again = Invoke-Drag 200 120
    $controlDrop = Invoke-Drag 740 350
    $controlEscaped = Invoke-Drag 740 350 -Cancel
    Save-Screenshot 'after-drags.png'
    Write-Host "Files landed: first=$first escaped=$escaped again=$again controlDrop=$controlDrop controlEscaped=$controlEscaped"

    $app.Refresh()
    if ($app.HasExited -or -not $app.Responding) { throw 'The app stopped responding' }
    if ($first -ne 1 -or $again -ne 1) { throw 'A drag from the app did not land exactly once' }
    if ($escaped -ne 0) { Write-Host '::warning::Esc did not cancel the drag from the app' }
    $drops = @(Get-Content $dropLog | Where-Object { $_ -ne 'control' })
    foreach ($file in $drops) {
        if ((Get-FileHash $file).Hash -ne (Get-FileHash "$PSScriptRoot/assets/drag-test.wav").Hash) {
            throw "$file is not the test WAV"
        }
    }
} finally {
    $app, $target | Where-Object { -not $_.HasExited } | Stop-Process
}
