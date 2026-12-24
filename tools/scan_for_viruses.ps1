# Scans a folder and its zipped copy with an updated Microsoft Defender, and fails on any detection.
param([string]$Folder)

$defender = "$env:ProgramFiles\Windows Defender\MpCmdRun.exe"
function Invoke-Scan([string]$Path) {
    # DisableRemediation also makes the scan ignore the folders that GitHub's machines exclude.
    $script:output = & $defender -Scan -ScanType 3 -File $Path -DisableRemediation | Out-String
    Write-Host $script:output
    return $LASTEXITCODE
}

& $defender -SignatureUpdate | Write-Host
Get-MpComputerStatus | Format-List AMServiceEnabled, AntivirusSignatureVersion, AntivirusSignatureLastUpdated | Out-String | Write-Host

# The standard harmless test file, which every scanner reports. It shows that scanning works here.
# It is written in two parts so that this script is not reported itself.
$test = Join-Path $env:RUNNER_TEMP 'scanner-test.txt'
[IO.File]::WriteAllText($test, 'X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR' + '-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*')
if ((Invoke-Scan $test) -eq 0) { throw 'Defender did not report its own test file, so its answers mean nothing' }

$zip = Join-Path $env:RUNNER_TEMP 'scan.zip'
Compress-Archive $Folder $zip -Force
foreach ($path in (Resolve-Path $Folder).Path, $zip) {
    if ((Invoke-Scan $path) -ne 0) {
        # Shows on the job's page whether this is a detection or a scan that broke off.
        Write-Host "::error title=Defender::$($script:output.Trim() -replace '\r?\n', '%0A')"
        throw "Defender reported $path"
    }
}
Write-Host 'ok: Defender found nothing'
