. "$PSScriptRoot/equipment-device-input.ps1"

$scratch = Join-Path $script:Repo 'work/paused-pipboy-parity'
New-Item -ItemType Directory -Path $scratch -Force | Out-Null
$take = Join-Path $scratch 'tabs'
$marks = [Collections.Generic.List[object]]::new()

function Timed-Grip([string]$name, [string]$hand, [int]$menu) {
    Send-XR 'trigger r .99'
    Start-Sleep -Milliseconds 170
    $qpc = [Diagnostics.Stopwatch]::GetTimestamp()
    Send-XR "grip $hand 1"
    $ack = Get-Content -LiteralPath (Join-Path $script:Session 'ack.txt') -TotalCount 1
    if ($ack -notmatch '^seq=\d+ frame=(\d+) error=-$') { throw "Missing XR acknowledgment for $name ($ack)" }
    $marks.Add([pscustomobject]@{name=$name; qpc=$qpc; appliedFrame=[long]$Matches[1]})
    Start-Sleep -Milliseconds 155
    Send-XR @("grip $hand 0",'trigger r 0')
    Start-Sleep -Milliseconds 380
    Assert-Equal (Get-Native 'GetActiveMenuMode') $menu $name
}

Send-XR @('input clear','profile touch','head valid on','btn a press 170')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650',
          'hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Send-XR 'trigger l .96'
Start-Sleep -Milliseconds 190
Send-XR 'trigger l 0'
Start-Sleep -Milliseconds 850
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'Paused Pip-Boy opens to Items'
Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 720'
Start-Sleep -Milliseconds 850

$suffixes = '.mp4','.json','.marks.json','.ready.json','.stop'
try {
    foreach ($suffix in $suffixes) {
        if (Test-Path -LiteralPath "$take$suffix") { Remove-Item -LiteralPath "$take$suffix" }
    }
    Send-XR 'video on'
    $recorder = Start-Process python.exe -WindowStyle Hidden -PassThru -ArgumentList @(
        ('"{0}/record-eyes.py"' -f $PSScriptRoot), '--pid', $gameId, '--eye', 'stereo', '--fps', 60,
        '--seconds', 46, '--out', ('"{0}.mp4"' -f $take), '--stop-file', ('"{0}.stop"' -f $take))
    try {
        $deadline = [datetime]::UtcNow.AddSeconds(12)
        while (!(Test-Path -LiteralPath "$take.ready.json")) {
            if ($recorder.HasExited -or [datetime]::UtcNow -gt $deadline) { throw 'Stereo final-eye recorder did not start' }
            Start-Sleep -Milliseconds 30
        }
        Start-Sleep -Milliseconds 300
        foreach ($repeat in 1..3) {
            Timed-Grip 'Items to Stats' l 1003
            Timed-Grip 'Stats to Items' r 1002
            Timed-Grip 'Items to Data' r 1023
            Timed-Grip 'Data to Items' l 1002
            Timed-Grip 'Items to Data' r 1023
            Timed-Grip 'Data to FILTHY' r 1023
            Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/RobCoEyebotWrist/Settings/visible"') 1 'FILTHY appears on the active Data surface'
            Timed-Grip 'FILTHY to Stats' r 1003
            Timed-Grip 'Stats to FILTHY' l 1005
            Timed-Grip 'FILTHY to Data' l 1023
            Timed-Grip 'Data to Items' l 1002
        }
    } finally {
        New-Item -Path "$take.stop" -ItemType File -Force | Out-Null
        if (!$recorder.WaitForExit(15000)) { $recorder.Kill(); throw 'Final-eye recorder did not finish' }
        Send-XR 'video off'
        $marks | ConvertTo-Json | Set-Content -LiteralPath "$take.marks.json"
    }
    if ($recorder.ExitCode -ne 0) { throw 'Final-eye recording failed' }
    & python.exe -B "$PSScriptRoot/measure-paused-pipboy-latency.py" $take --summary
    if ($LASTEXITCODE -ne 0) { throw 'Final-eye timing analysis failed' }
    Get-Content -LiteralPath "$script:Session/filthy-tab-latency.txt" -Tail 6
} finally {
    foreach ($suffix in $suffixes) {
        if (Test-Path -LiteralPath "$take$suffix") { Remove-Item -LiteralPath "$take$suffix" }
    }
}
