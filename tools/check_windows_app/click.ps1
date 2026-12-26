param([int]$X, [int]$Y, [switch]$Press, [string]$Keys)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -Namespace N -Name M -MemberDefinition '[DllImport("user32.dll")] public static extern void mouse_event(uint f, int x, int y, uint d, UIntPtr e);'
if ($Keys) { [Windows.Forms.SendKeys]::SendWait($Keys); exit }
foreach ($i in 0..3) { [Windows.Forms.Cursor]::Position = New-Object Drawing.Point ($X + $i - 3), $Y; [N.M]::mouse_event(1, 0, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 30 }
if ($Press) { [N.M]::mouse_event(2, 0, 0, 0, [UIntPtr]::Zero); Start-Sleep -Milliseconds 80; [N.M]::mouse_event(4, 0, 0, 0, [UIntPtr]::Zero) }
