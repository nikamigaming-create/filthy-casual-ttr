. "$PSScriptRoot\pool-equipment-helpers.ps1"
$ErrorActionPreference='Stop'
function TestFunctions([string]$Path,[string[]]$Names){
    $ast=[Management.Automation.Language.Parser]::ParseFile($Path,[ref]$null,[ref]$null)
    foreach($name in $Names){
        $entry=$ast.Find({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $name},$true)
        if(!$entry){throw "Missing test function $name"}
        $entry.Extent.Text.Replace('$PSScriptRoot',$PSScriptRoot)
    }
}
foreach($src in (TestFunctions "$PSScriptRoot\pool-equip-check.ps1" @('Open-PoolWheel','Draw-PoolCue','Cue-Pose'))){Invoke-Expression $src}
foreach($src in (TestFunctions "$PSScriptRoot\pool-equipped-shot.ps1" @('Set-ShotMode'))){Invoke-Expression $src}
function MatchState {
    $path=Join-Path $script:Session 'pool-match-state.json'
    for($i=0;$i -lt 8;$i++){
        try{if((Get-Item -LiteralPath $path).LastWriteTimeUtc -ge $startTime){return Get-Content -LiteralPath $path -Raw|ConvertFrom-Json}}catch{}
        Start-Sleep -Milliseconds 40
    }
    throw 'Match state unavailable'
}
function RecordEye([string]$Take,[int]$Seconds) {
    Send-XR 'video on'
    $path=Join-Path $script:Repo "evidence\pool-$Take-$sessionId.mp4"
    $argsForRecorder=@(("`"$PSScriptRoot\record-eyes.py`""),'--pid',$sessionId,'--out',("`"$path`""),'--eye','right','--fps','30','--seconds',$Seconds)
    $p=Start-Process python.exe -ArgumentList $argsForRecorder -WindowStyle Hidden -PassThru
    $until=[DateTime]::UtcNow.AddSeconds(10)
    do{Start-Sleep -Milliseconds 100}while(!(Test-Path ([IO.Path]::ChangeExtension($path,'.ready.json'))) -and !$p.HasExited -and [DateTime]::UtcNow -lt $until)
    if(!(Test-Path ([IO.Path]::ChangeExtension($path,'.ready.json')))){throw 'Composed eye recorder did not start'}
    return $p
}
function AwaitActor([int]$Minimum) {
    $end=[datetime]::UtcNow.AddSeconds(48)
    do{Start-Sleep -Milliseconds 180;$match=MatchState;if($match.shots -ge $Minimum -and !$match.moving -and !$match.shotPending -and !$match.turn){return $match}}while([datetime]::UtcNow -lt $end)
    throw "Sunny turn timed out (shots=$($match.shots), turn=$($match.turn), moving=$($match.moving), actorStarted=$($match.actorStarted))"
}
function TableCamera {
    Send-Game @('sc_recording_camera_on','sc_rig_snapshot')|Out-Null
    $view=& python "$PSScriptRoot\pool-sunny-staging.py" wide
    if($LASTEXITCODE){throw 'Both-player table camera not available'}
    Send-XR $view
    Start-Sleep -Milliseconds 350
}
function PlayerCamera {
    Send-XR 'spectator off'
    Send-Game 'sc_recording_camera_off'|Out-Null
}
function Aim-SupportedCueAtBall {
    for($attempt=0;$attempt -lt 15;$attempt++){
        $w=Read-PoolPose
        if($w.stancePhase -ne 1){throw 'Bridge left the shaft while aiming'}
        $ball=(Get-PoolEquipment).items[8].tracking
        $toBall=@(0.,0.,0.);$distance=0.;$lever=0.;$along=0.
        for($j=0;$j -lt 3;$j++){
            $toBall[$j]=$ball[$j]-$w.rearSocket[$j];$distance+=$toBall[$j]*$toBall[$j]
            $along+=($ball[$j]-$w.tip[$j])*$w.axis[$j]
        }
        $distance=[Math]::Sqrt($distance)
        $side=0.
        for($j=0;$j -lt 3;$j++){
            $toBall[$j]/=$distance
            $lever+=($w.bridgeSocket[$j]-$w.rearSocket[$j])*$toBall[$j]
            $side+=[Math]::Pow($ball[$j]-$w.tip[$j]-$along*$w.axis[$j],2)
        }
        $side=[Math]::Sqrt($side)
        if($side -lt .008 -and $along -gt .045 -and $along -lt .13){
            Write-Output ("Supported address: {0:F1} mm off the ball centre, {1:F1} cm back." -f (1000*$side),(100*$along));return
        }
        # Adjust the actual bridge fingers a little at a time as a player does
        # after settling on the rail. The native braced cue supplies all geometry.
        $hand=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).handL
        $delta=@(0.,0.,0.);$length=0.
        for($j=0;$j -lt 3;$j++){
            $miss=$ball[$j]-$w.tip[$j]-$along*$w.axis[$j]
            $delta[$j]=$miss*$lever/$distance
            $length+=$delta[$j]*$delta[$j]
        }
        $step=[Math]::Min(.75,.006/[Math]::Max(.0001,[Math]::Sqrt($length)))
        Write-Output ("Sight correction {0}: miss {1:F1} mm, gap {2:F1} cm" -f $attempt,(1000*$side),(100*$along))
        $next=for($j=0;$j -lt 3;$j++){$hand.pos[$j]+$step*$delta[$j]}
        Send-XR @(('hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 240' -f $next[0],$next[1],$next[2],$hand.ypr[0],$hand.ypr[1],$hand.ypr[2]))
        Start-Sleep -Milliseconds 370
    }
    throw "Could not sight the actual supported cue at the ball (offset=$side m, gap=$along m)"
}
Load-PoolEquipment
$startTime=[DateTime]::UtcNow
$sessionId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
Send-Game @('Call ({ref cue} => player.AddItem cue 1) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "800")','player.MoveTo 00104E85 0 100 0','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game 'expr SunnyRef.Activate player'|Out-Null;Start-Sleep -Seconds 5
$a=Get-Addon;Pool-Look $a.speakerTracking 500
Send-XR 'btn a press 200'
$limit=[DateTime]::UtcNow.AddSeconds(15)
do{Start-Sleep -Milliseconds 170;$active=Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$active -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $active 1 'Sunny accepts the native dialogue invitation'
Assert-Equal (MatchState).mode 2 'Sunny is the actual opponent'
Send-Game 'player.MoveTo 00107D7B 135 0 -24'|Out-Null
try{
    TableCamera
    $opening=RecordEye 'sunny-opens' 12
    $before=AwaitActor 1
    Assert-Equal $before.turn 0 'Sunny finishes her opening visit and returns control'
    if(!$opening.WaitForExit(15000) -or $opening.ExitCode){throw 'Opening shot capture failed'}
}finally{PlayerCamera;Send-XR 'video off'}
Set-ShotMode $false
Draw-PoolCue
Send-XR @('input clear','head to .02 .53 -.45 0 -16 0 700','hand r to grip .08 .72 -.10 0 0 0 700','hand l to grip -.20 .65 -.25 0 0 0 700')
Start-Sleep -Milliseconds 900
$place=& python "$PSScriptRoot\pool-sunny-staging.py" rail|ConvertFrom-Json
if($LASTEXITCODE -ne 0 -or !$place){throw 'No reachable real shot from this game state'}
$plan="$script:Repo\work\pool-equipment\sunny-live-$sessionId.json"
@{pid=$sessionId;worldAxis=$place.axis}|ConvertTo-Json|Set-Content $plan
Send-Game @(('player.SetPos X {0:F4}' -f $place.address[0]),('player.SetPos Y {0:F4}' -f $place.address[1]),'player.SetPos Z 3457','CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 900
Ensure-PoolGameplay
if(!(Get-Native 'player.IsWeaponOut')){Draw-PoolCue}
Face-PoolItem 8
Send-XR 'hand r to grip .18 .47 -.38 0 -53 0 700'
Start-Sleep -Milliseconds 820
$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 600
& python "$PSScriptRoot\pool-native-cue-fit.py" $plan
if($LASTEXITCODE){throw 'Cue did not reach the real ball'}
$w=Read-PoolPose
$watch=for($i=0;$i -lt 3;$i++){.36*$w.rearSocket[$i]+.64*$w.tip[$i]};Pool-Look $watch 400
foreach($i in 1,2){Cue-Pose 'bridge' 'l'}
foreach($i in 1..4){Move-Bridge .46;if((Read-PoolPose).stanceReady){break}}
Send-XR 'trigger l .85';Start-Sleep -Milliseconds 350
Assert-Equal (Read-PoolPose).stancePhase 1 'Left palm and trigger enter an actual supported stance in the match'
Aim-SupportedCueAtBall
Send-XR 'trigger r .85';Start-Sleep -Milliseconds 360
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 200
Assert-Equal (Read-PoolPose).stancePhase 2 'Actual two-handed cue locks on its supported shot line'
$before=MatchState
$playerHealth=Get-Native 'player.GetAV Health';$sunnyHealth=Get-Native 'SunnyRef.GetAV Health'
$exchange=RecordEye 'sunny-exchange' 35
try{
    $grip=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).handR
    $axis=(Read-PoolPose).axis
    Start-Sleep -Milliseconds 600
    foreach($motion in @(@(-.14,740),@(.18,180))){
        $d=$motion[0];$duration=$motion[1]
        Send-XR @(('hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} {6}' -f ($grip.pos[0]+$axis[0]*$d),($grip.pos[1]+$axis[1]*$d),($grip.pos[2]+$axis[2]*$d),$grip.ypr[0],$grip.ypr[1],$grip.ypr[2],$duration))
        Start-Sleep -Milliseconds ($duration+220)
    }
    $impactDeadline=[DateTime]::UtcNow.AddSeconds(3)
    do{Start-Sleep -Milliseconds 100;$shot=MatchState}while($shot.shots -eq $before.shots -and [DateTime]::UtcNow -lt $impactDeadline)
    Assert-Equal $shot.shots ($before.shots+1) 'Player makes one supported shot against Sunny'
    Save-Eyes 'pool-sunny-supported-player'|Out-Host
    Send-XR @('trigger l 0','hand l to grip -.22 .65 -.10 0 25 0 800','hand r to grip .24 .63 -.10 0 25 0 800')
    Start-Sleep -Milliseconds 850
    TableCamera
    $after=AwaitActor ($shot.shots+1)
    Assert-Equal ($after.shots -gt $shot.shots) $true 'Sunny replies in this same match'
    Assert-Equal (Get-Native 'player.GetAV Health') $playerHealth 'Player health maintained through the exchange'
    Assert-Equal (Get-Native 'SunnyRef.GetAV Health') $sunnyHealth 'Sunny health maintained through the exchange'
    $after|ConvertTo-Json -Depth 6|Set-Content "$script:Repo\work\pool-equipment\sunny-reply-$sessionId.json"
    Save-Eyes 'pool-sunny-supported-table'|Out-Host
    if(!$exchange.WaitForExit(37000) -or $exchange.ExitCode){throw 'Turn exchange capture failed'}
}finally{PlayerCamera;Send-XR 'video off'}
Set-ShotMode $false
Send-XR @('input clear','btn b press 180');Start-Sleep -Milliseconds 600
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Sunny match exits to regular play'
