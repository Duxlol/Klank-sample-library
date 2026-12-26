# Drags one row of the app onto a plain Windows drop target with real mouse input, and prints the
# path of the file that landed. FL Studio itself is tested by hand.
param([int]$AppId, [int]$X, [int]$Y, [string]$DropLog, [switch]$Cancel, [switch]$DropTarget, [switch]$Place)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

if ($DropTarget) {
    $form = New-Object Windows.Forms.Form -Property @{
        Text = 'Drop target'; StartPosition = 'Manual'; Left = 700; Top = 40
        Width = 300; Height = 300; AllowDrop = $true; TopMost = $true
    }
    function Note($what) { [IO.File]::AppendAllText("$DropLog.log", "$([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()) target $what`n") }
    $form.Add_Shown({ Note 'shown' })
    $form.Add_DragEnter({ $_.Effect = 'Copy'; Note 'enter' })
    $form.Add_DragLeave({ Note 'leave' })
    $form.Add_DragDrop({ Note 'drop'; $_.Data.GetData('FileDrop') | Set-Content $DropLog -Encoding UTF8; Note 'written' })
    $form.Add_MouseMove({ Note 'plain mouse' })
    [void]$form.ShowDialog()
    exit
}

Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class Native {
    [StructLayout(LayoutKind.Sequential)] public struct Point { public int X, Y; }
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, int x, int y, uint data, UIntPtr extra);
    [DllImport("user32.dll")] public static extern void keybd_event(byte key, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool MoveWindow(IntPtr window, int x, int y, int width, int height, bool repaint);
    [DllImport("user32.dll")] public static extern bool ClientToScreen(IntPtr window, ref Point point);
}
'@

function Move-Mouse([int]$ToX, [int]$ToY) {
    $from = [Windows.Forms.Cursor]::Position
    foreach ($step in 0..20) {
        $position = New-Object Drawing.Point ([int]($from.X + ($ToX - $from.X) * $step / 20)), ([int]($from.Y + ($ToY - $from.Y) * $step / 20))
        [Windows.Forms.Cursor]::Position = $position
        # A zero-length move makes Windows report the new position as mouse input.
        [Native]::mouse_event(0x0001, 0, 0, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 30
    }
}

function Note($what) { $p = [Windows.Forms.Cursor]::Position; [IO.File]::AppendAllText("$DropLog.log", "$([DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()) mouse $what at $($p.X),$($p.Y)`n") }
$window = (Get-Process -Id $AppId).MainWindowHandle
if ($Place) {
    # Leaves room for the drop target beside the app.
    [void][Native]::MoveWindow($window, 10, 40, 680, 700, $true)
    exit
}

Remove-Item $DropLog, "$DropLog.log" -ErrorAction SilentlyContinue
$start = New-Object Native+Point -Property @{ X = $X; Y = $Y }
[void][Native]::ClientToScreen($window, [ref]$start)
$target = Start-Process powershell -PassThru -NoNewWindow -ArgumentList '-STA', '-ExecutionPolicy', 'Bypass', '-File', $PSCommandPath, '-DropLog', "`"$DropLog`"", '-DropTarget'
try {
    # The first PowerShell window on a fresh machine can take many seconds to open.
    $deadline = (Get-Date).AddSeconds(40)
    while (-not $target.MainWindowHandle) {
        if ((Get-Date) -gt $deadline) { throw 'The drop target did not open' }
        Start-Sleep -Milliseconds 250
        $target.Refresh()
    }
    Start-Sleep -Seconds 1
    Move-Mouse $start.X $start.Y
    Note 'down'
    [Native]::mouse_event(0x0002, 0, 0, 0, [UIntPtr]::Zero)
    Move-Mouse 850 200
    Note 'moved'
    Start-Sleep -Milliseconds 500
    if ($Cancel) {
        [Native]::keybd_event(0x1B, 1, 0, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 100
        [Native]::keybd_event(0x1B, 1, 2, [UIntPtr]::Zero)
        Start-Sleep -Milliseconds 500
    }
    Note 'up'
    [Native]::mouse_event(0x0004, 0, 0, 0, [UIntPtr]::Zero)
    Start-Sleep -Seconds 1
    # Longer than the check waits, to see if a missing file still comes.
    if (-not (Test-Path $DropLog)) { Note 'nothing after a second'; Start-Sleep -Seconds 6; Note "after 7 seconds: $(Test-Path $DropLog)" }
    if (-not (Get-Process -Id $AppId).Responding) { throw 'The app stopped responding' }
} finally {
    Stop-Process $target
}
