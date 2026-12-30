. "$PSScriptRoot/equipment-device-input.ps1"

$scratch = Join-Path $script:Repo 'work/paused-pipboy-latency'
New-Item -ItemType Directory -Path $scratch -Force | Out-Null
$take = Join-Path $scratch 'transitions'
$marks = [Collections.Generic.List[object]]::new()
$dataFilthyMode = if ($env:FC_PIPBOY_DATA_HOST -eq '1') { 1023 } else { 1005 }

function Assert-FilthyFromData {
    Assert-Equal (Page).title 'GENERAL SETTINGS' 'Data entry opens FILTHY General'
    if ($dataFilthyMode -eq 1023) {
        Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/RobCoEyebotWrist/Settings/visible"') 1 'FILTHY settings own the Data surface'
        Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/MM_MainRect/visible"') 0 'Stock Data content is hidden while FILTHY is open'
    }
}

function Assert-StockDataRestored {
    Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/MM_MainRect/visible"') 1 'Stock Data content is restored'
    Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/RobCoEyebotWrist/visible"') 0 'FILTHY is hidden on the stock Data page'
}

function Toggle-PausedPipboy {
    Send-XR 'trigger l .96'
    Start-Sleep -Milliseconds 190
    Send-XR 'trigger l 0'
    Start-Sleep -Milliseconds 850
}

function Send-Timed([string]$name, [string]$command) {
    $published = [Diagnostics.Stopwatch]::GetTimestamp()
    Send-XR $command
    $ack = Get-Content -LiteralPath (Join-Path $script:Session 'ack.txt') -TotalCount 1
    if ($ack -notmatch '^seq=\d+ frame=(\d+) error=-$') { throw "Missing XR acknowledgment for $name ($ack)" }
    $marks.Add([pscustomobject]@{name=$name; qpc=$published; appliedFrame=[long]$Matches[1]})
}

function Switch-Timed([string]$name, [string]$hand, [int]$expected) {
    Send-XR 'trigger r .99'
    Start-Sleep -Milliseconds 240
    Send-Timed "$name press" "grip $hand 1"
    Start-Sleep -Milliseconds 190
    Send-Timed "$name release" "grip $hand 0"
    Send-XR 'trigger r 0'
    Start-Sleep -Milliseconds 250
    Assert-Equal (Get-Native 'GetActiveMenuMode') $expected $name
    if ($name -like 'Data to FILTHY*') { Assert-FilthyFromData }
}

Send-XR @('input clear','profile touch','head valid on','btn a press 170')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650',
          'hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Toggle-PausedPipboy
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'Paused Pip-Boy opens to Items'
Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 720'
Start-Sleep -Milliseconds 850
Category
Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'Paused Pip-Boy starts the timed take on Data'

$poseTag = 'paused-pipboy-latency-quad'
$takeSuffixes = '.stop','.ready.json','.mp4','.json','.marks.json'
$shotSuffixes = '.json','_left.png','_right.png','_sbs.png',
    '-source.json','-source_left.png','-source_right.png','-source_sbs.png'
try {
    $poseShot = & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Out "$scratch/$poseTag" -Quiet

    $stop = "$take.stop"
    foreach ($suffix in $takeSuffixes) {
        if (Test-Path -LiteralPath "$take$suffix") { Remove-Item -LiteralPath "$take$suffix" }
    }
    Send-XR 'video on'
    $recorder = Start-Process python.exe -WindowStyle Hidden -PassThru -ArgumentList @(
        ('"{0}/record-eyes.py"' -f $PSScriptRoot),'--pid',$gameId,'--eye','stereo','--fps',60,'--seconds',25,
        '--out',('"{0}.mp4"' -f $take),'--stop-file',('"{0}"' -f $stop))
    try {
        $deadline = [datetime]::UtcNow.AddSeconds(12)
        while (!(Test-Path -LiteralPath "$take.ready.json")) {
            if ($recorder.HasExited -or [datetime]::UtcNow -gt $deadline) { throw 'Stereo final-eye recorder did not start' }
            Start-Sleep -Milliseconds 30
        }
        Start-Sleep -Milliseconds 300
        Switch-Timed 'Data to FILTHY first' r $dataFilthyMode
        Switch-Timed 'FILTHY to Stats' r 1003
        Switch-Timed 'Stats to FILTHY' l 1005
        Switch-Timed 'FILTHY to Data' l 1023
        Assert-Equal (Get-Native 'GetUIFloat "MapMenu/visible"') 1 'The native Data menu is visible again'
        Switch-Timed 'Data to FILTHY again' r $dataFilthyMode
        Start-Sleep -Milliseconds 550
        foreach ($row in 1..3) {
            Send-Timed "General browse to row $row" 'stick r 0 -1'
            Start-Sleep -Milliseconds 130
            Send-XR 'stick r center'
            Start-Sleep -Milliseconds 250
            Assert-Equal (Page).selected $row "General selection reached row $row"
        }
        Send-Timed 'General to Wrist flashlight' 'btn a press 170'
        Start-Sleep -Milliseconds 330
        Assert-Equal (Page).title 'WRIST FLASHLIGHT' 'A opens Wrist flashlight while paused'
        Send-Timed 'Wrist flashlight to General' 'btn b press 170'
        Start-Sleep -Milliseconds 400
        Assert-Equal (Page).title 'GENERAL SETTINGS' 'B returns to General while paused'
        Switch-Timed 'FILTHY to Data for stock comparison' l 1023
        if ($dataFilthyMode -eq 1023) { Assert-StockDataRestored }
        Switch-Timed 'Data to native Items' l 1002
        Switch-Timed 'Native Items to Data' r 1023
        Point-At .88 .905 $poseShot.Json
        Start-Sleep -Milliseconds 550
        Send-Timed 'Data pointer to FILTHY' 'trigger r .96'
        Start-Sleep -Milliseconds 220
        Send-XR 'trigger r 0'
        Start-Sleep -Milliseconds 1250
        Assert-Equal (Get-Native 'GetActiveMenuMode') $dataFilthyMode 'Pointing opens FILTHY from Data'
        Assert-FilthyFromData
    } finally {
        New-Item -Path $stop -ItemType File -Force | Out-Null
        if (!$recorder.WaitForExit(15000)) { $recorder.Kill(); throw 'Final-eye recorder did not finish' }
        Send-XR 'video off'
        $marks | ConvertTo-Json | Set-Content -LiteralPath "$take.marks.json"
    }
    if ($recorder.ExitCode -ne 0) { throw 'Final-eye recording failed' }
    Get-Content -LiteralPath "$script:Session/filthy-tab-latency.txt" -Tail 3
    $timingLimit = if ($dataFilthyMode -eq 1023) { @('--max-data-entry-ms','250') } else { @() }
    & python.exe -B "$PSScriptRoot/measure-paused-pipboy-latency.py" $take @timingLimit
    if ($LASTEXITCODE -ne 0) { throw 'Final-eye timing analysis failed' }
    if ($dataFilthyMode -eq 1023) {
        Point-Click .313 .905 $poseShot.Json
        Assert-Equal (Get-Native 'GetActiveMenuMode') 1003 'Pointing at stock Stats leaves Data-hosted FILTHY'
        Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 720'
        Start-Sleep -Milliseconds 850
        Category l
        Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Rightmost tab reopens from Stats'
        Category l
        Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'Stock Data reopens'
        Assert-StockDataRestored
        Point-Click .88 .905 $poseShot.Json
        Assert-FilthyFromData
        Send-XR 'hand r to grip -.045 .96 -.28 0 -15 0 650'
        Start-Sleep -Milliseconds 850
        Toggle-PausedPipboy
        Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Closing Data-hosted FILTHY resumes the world'
        Toggle-PausedPipboy
        $menu = Get-Native 'GetActiveMenuMode'
        Assert-Equal ($menu -in 1002,1003,1023) $true 'Reopening shows a stock Pip-Boy tab'
        Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 720'
        Start-Sleep -Milliseconds 850
        for ($index = 0; $index -lt 2 -and $menu -ne 1023; ++$index) {
            Category r
            $menu = Get-Native 'GetActiveMenuMode'
        }
        Assert-Equal $menu 1023 'Stock Data remains available after reopening the Pip-Boy'
        Assert-StockDataRestored
    }
} finally {
    foreach ($suffix in $takeSuffixes) {
        if (Test-Path -LiteralPath "$take$suffix") { Remove-Item -LiteralPath "$take$suffix" }
    }
    foreach ($directory in $scratch, (Join-Path $script:Session 'capture')) {
        foreach ($suffix in $shotSuffixes) {
            $file = Join-Path $directory ($poseTag + $suffix)
            if (Test-Path -LiteralPath $file) { Remove-Item -LiteralPath $file }
        }
    }
}
