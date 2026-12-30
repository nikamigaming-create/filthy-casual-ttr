$ErrorActionPreference = 'Stop'
$script:Repo = Split-Path $PSScriptRoot -Parent
$script:Session = Join-Path $script:Repo 'sim-session'
$privateQA = $env:FC_PRIVATE_REGRESSION -eq '1'
if ($privateQA) {
    $script:Session = Join-Path $script:Repo 'work/private-playtest'
    if ($env:SEATED_TEST_DIR -ne $script:Session -or $env:BVR_XRSIM_DIR -ne $script:Session) {throw 'Wrong private QA session'}
}
$script:GameLog = 'D:\SteamLibrary\steamapps\common\Fallout New Vegas\SeatedControls.log'
function Send-XR([string[]]$Lines) {
    & "$script:Repo\xrsim\xrsim-cmd.ps1" -Dir $script:Session -Lines $Lines -Quiet | Out-Null
}
function Send-WheelGesture([ValidateSet('l','r')][string]$Side) {
    $hold=if($Side -eq 'l'){'r'}else{'l'}
    # Each Send-XR waits at least 100 ms for the runtime acknowledgement.
    # Keep the first tap within the 300 ms limit and the modifier down
    # until after the second release, including on slower frames.
    Send-XR "thumbrest $hold on"
    Start-Sleep -Milliseconds 120
    Send-XR "thumbrest $Side on"
    Send-XR "thumbrest $Side off"
    Start-Sleep -Milliseconds 80
    Send-XR "thumbrest $Side on"
    Start-Sleep -Milliseconds 120
    Send-XR "thumbrest $Side off"
    Send-XR "thumbrest $hold off"
}
function Get-SimulatorState {
    $path = Join-Path $script:Session 'state.json'
    $deadline = [DateTime]::UtcNow.AddSeconds(2)
    while ($true) {
        try { return Get-Content -LiteralPath $path -Raw | ConvertFrom-Json }
        catch [System.IO.IOException] {
            if ([DateTime]::UtcNow -ge $deadline) { throw }
            Start-Sleep -Milliseconds 20
        }
    }
}
function Send-Game([string[]]$Lines) {
    $state = Get-SimulatorState
    if (!$state.sessionRunning -or !(Get-Process -Id $state.pid -ErrorAction SilentlyContinue)) { throw 'No live isolated simulator' }
    $path = Join-Path $script:Session 'game-command.txt'
    if (Test-Path -LiteralPath $path) { throw 'A native game command is already pending' }
    $before = @(Get-Content -LiteralPath $script:GameLog).Count
    # Publish complete commands atomically: the native poll must never see an empty/partial file.
    $pending = Join-Path $script:Session ('game-command-' + [guid]::NewGuid().ToString('N') + '.tmp')
    try {
        [IO.File]::WriteAllLines($pending, $Lines)
        [IO.File]::Move($pending, $path)
    } finally { if(Test-Path -LiteralPath $pending){Remove-Item -LiteralPath $pending} }
    $deadline = [DateTime]::UtcNow.AddSeconds(8)
    while (Test-Path -LiteralPath $path) {
        if ([DateTime]::UtcNow -gt $deadline) { throw 'Native mailbox timed out' }
        Start-Sleep -Milliseconds 50
    }
    Start-Sleep -Milliseconds 80
    return @(Get-Content -LiteralPath $script:GameLog | Select-Object -Skip $before)
}
function Get-Addon {
    $path=Join-Path $script:Session 'addon-state.json'
    $before=if(Test-Path -LiteralPath $path){(Get-Item -LiteralPath $path).LastWriteTimeUtc.Ticks}else{0}
    $pidExpected=(Get-SimulatorState).pid
    Send-Game @('sc_state') | Out-Null
    $deadline=[DateTime]::UtcNow.AddSeconds(8)
    do {
        if((Test-Path -LiteralPath $path) -and (Get-Item -LiteralPath $path).LastWriteTimeUtc.Ticks -gt $before){
            try {$value=Get-Content -LiteralPath $path -Raw|ConvertFrom-Json;if($value.pid -eq $pidExpected){return $value}}catch{}
        }
        Start-Sleep -Milliseconds 25
    }while([DateTime]::UtcNow -lt $deadline)
    throw 'Native state response was not refreshed by this session'
}
function Get-Native([string]$Expression) {
    $lines = Send-Game @("expr $Expression")
    $result = $lines | Where-Object { $_ -like '*TEST EXPR*' } | Select-Object -Last 1
    if ($result -notmatch 'ok=1 type=(\d+) number=([^ ]+) form=([0-9A-F]+)') { throw "Native expression failed: $Expression : $result" }
    if ($Matches[1] -eq '2') { return [Convert]::ToInt32($Matches[3],16) }
    if ($Matches[1] -ne '1') { throw "Native expression did not return a number or form: $Expression : $result" }
    return [double]::Parse($Matches[2],[Globalization.CultureInfo]::InvariantCulture)
}
function Save-Eyes([string]$Name) {
    $destination=if($privateQA){Join-Path $script:Session 'check-eyes'}else{"$script:Repo\evidence\$Name"}
    & "$script:Repo\xrsim\xrsim-shot.ps1" -Dir $script:Session -Out $destination -Quiet |
        Select-Object Frame,SessionState,Layers,NonBlackPctL,NonBlackPctR
}
function Assert-Equal($Actual,$Expected,[string]$Claim) {
    $record=[ordered]@{time=[DateTime]::UtcNow.ToString('o');claim=$Claim;actual=$Actual;expected=$Expected;pass=($Actual -eq $Expected)}
    $claims=if($privateQA){Join-Path $script:Session 'assertions.jsonl'}else{"$script:Repo\evidence\assertions.jsonl"}
    $record | ConvertTo-Json -Compress -Depth 5 | Add-Content -LiteralPath $claims
    if ($Actual -ne $Expected) { throw "$Claim : expected $Expected, got $Actual" }
    Write-Output "PASS: $Claim ($Actual)"
}
function Park-Hands {
    Send-XR @('hand l grip pose -0.35 0.60 -0.10 0 0 0','hand r grip pose 0.35 0.60 -0.10 0 0 0','trigger l 0','trigger r 0','grip l 0','grip r 0')
    Start-Sleep -Milliseconds 180
}
function Touch-Slot([int]$Slot,[int]$Hand=1,[double[]]$Right=@()) {
    $a=Get-Addon
    if($privateQA -and $script:useTrackingSlots){
        # Tracking-space targets are available even on a cap-only page.
        # Wait for the requested wheel to open, without sending a second gesture.
        for($poll=0;$poll -lt 6 -and $a.openHand -lt 0;$poll++){
            Start-Sleep -Milliseconds 80
            $a=Get-Addon
        }
        if($a.openHand -lt 0){throw "Wheel did not open before touch of slot $Slot"}
        $handName=if($Hand -eq 1){'r'}else{'l'}
        for($try=0;$try -lt 5;$try++){
            $item=@($a.previews|Where-Object slot -eq $Slot)[0]
            if(!$item){throw "Missing wheel slot $Slot"}
            $state=Get-SimulatorState
            $pose=if($Hand -eq 1){$state.handR.pos}else{$state.handL.pos}
            $at=$a.selectorPalms[$Hand]
            $v=@(foreach($axis in 0..2){$pose[$axis]+$item.tracking[$axis]-$at[$axis]})
            Send-XR ("hand {0} grip pos {1:F5} {2:F5} {3:F5}" -f $handName,$v[0],$v[1],$v[2])
            Start-Sleep -Milliseconds 240
            $a=Get-Addon
            if($a.openHand -lt 0){return $a}
        }
        $state=Get-SimulatorState
        $target=@($a.previews|Where-Object slot -eq $Slot)[0]
        $pose=if($Hand -eq 1){$state.handR.pos}else{$state.handL.pos}
        $trace=[ordered]@{hand=$handName;controller=$pose;palm=$a.selectorPalms[$Hand];item=$target.tracking;form=$target.form;wheel=$a.openHand;selected=$a.selected;page=$a.wheelPage;head=$state.head.pos}
        throw "Could not touch slot $Slot $(ConvertTo-Json -InputObject $trace -Compress -Depth 4)"
    }
    if ($a.previews.Count -lt 2 -and $Right.Count -ne 2) { throw 'Touch-Slot needs two items or a previously measured right vector' }
    $target=@($a.previews | Where-Object slot -eq $Slot)[0].center
    if($Right.Count -eq 2){$rx=$Right[0];$ry=$Right[1]}else{
        $dx=$a.previews[1].center[0]-$a.previews[0].center[0]
        $dy=$a.previews[1].center[1]-$a.previews[0].center[1]
        $length=[Math]::Sqrt($dx*$dx+$dy*$dy)
        if($length -le 0.001){throw 'Touch-Slot needs a measured right vector for vertically aligned previews'}
        $rx=$dx/$length; $ry=$dy/$length
    }
    $h=if($Hand -eq 1){'r'}else{'l'}
    for($attempt=0;$attempt -lt 4;$attempt++) {
        $a=Get-Addon
        if($a.openHand -lt 0){return $a}
        $state=Get-Content "$script:Session\state.json" -Raw | ConvertFrom-Json
        $pose=if($Hand -eq 1){$state.handR.pos}else{$state.handL.pos}
        $ex=$target[0]-$a.palms[$Hand][0];$ey=$target[1]-$a.palms[$Hand][1];$ez=$target[2]-$a.palms[$Hand][2]
        $px=$pose[0]+($rx*$ex+$ry*$ey)/70
        $py=$pose[1]+$ez/70
        $pz=$pose[2]-(-$ry*$ex+$rx*$ey)/70
        Send-XR @(("hand {0} grip pos {1:F5} {2:F5} {3:F5}" -f $h,$px,$py,$pz))
        Start-Sleep -Milliseconds 220
    }
    return Get-Addon
}
