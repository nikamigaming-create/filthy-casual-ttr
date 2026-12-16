param([switch]$Record,[switch]$Easy)
$check=Get-Content "$PSScriptRoot\pool-equip-check.ps1" -Raw
$end=$check.IndexOf("Send-XR @('hand r to grip .08")
if($end -lt 0){throw 'Reviewed cue setup boundary changed'}
$setup=$check.Substring(0,$end).Replace('$PSScriptRoot',$PSScriptRoot)
Invoke-Expression $setup
function Set-ShotMode([bool]$useEasy) {
    $ini='D:\TTWVR\MO2\profiles\FC QA Pool controls\RC17-Play.ini.pool.ini'
    $isEasy=(Test-Path -LiteralPath $ini) -and (Select-String -LiteralPath $ini -Pattern '^EasyShot=1$' -Quiet)
    if($isEasy -eq $useEasy){return}
    Send-Game 'TogglePipBoy 1002'|Out-Null;Start-Sleep -Milliseconds 800
    foreach($id in @(7101,7128,7124,7123)){
        Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id)|Out-Null
        Start-Sleep -Milliseconds 400
    }
    Assert-Equal (Select-String -LiteralPath $ini -Pattern '^EasyShot=1$' -Quiet) $useEasy 'Native Pool tab saved the requested shot mode'
    Send-Game 'CloseAllMenus'|Out-Null;Start-Sleep -Milliseconds 600
}
Set-ShotMode $Easy.IsPresent
Send-Game @('player.SetPos X 208','player.SetPos Y -305','player.SetPos Z 3457')|Out-Null
Send-XR @('input clear','head to .17 .70 -.49 0 -32 0 900','hand r to grip .08 .78 -.10 0 0 0 900','hand l to grip -.20 .78 -.25 0 0 0 900')
Start-Sleep -Milliseconds 1300
Send-Game @('player.SetPos X 208','player.SetPos Y -305','player.SetPos Z 3457')|Out-Null
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool remains active with the cue drawn at the table'
Send-Game @('CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 2000
Ensure-PoolGameplay
Start-Sleep -Milliseconds 500
Send-Game @('player.SetPos X 208','player.SetPos Y -305','player.SetPos Z 3457')|Out-Null
Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool survives a native dialogue interruption'
if((Get-Native 'player.IsWeaponOut') -eq 0){
 Assert-Equal (Get-Native 'player.GetEquippedObject 5') 17222 'Put-away cue remains equipped'
 Draw-PoolCue
}
Assert-Equal (Get-Native 'player.IsWeaponOut') 1 'Player explicitly draws the selected cue'
Face-PoolItem 8

$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 700
& python "$PSScriptRoot\pool-native-cue-fit.py"
if($LASTEXITCODE -ne 0){throw 'Native cue fit failed'}
$w=Read-PoolPose
$watch=for($j=0;$j -lt 3;$j++){.55*$w.rearSocket[$j]+.45*$w.tip[$j]}
Pool-Look $watch 500
for($i=0;$i -lt 2;$i++){Cue-Pose 'bridge' 'l'}
foreach($n in 1..4){Move-Bridge;if((Read-PoolPose).stanceReady){break}}
Get-Content "$script:Session\pool-weapon.json" -Raw|Set-Content "$script:Repo\work\pool-equipment\pre-bridge.json"
Save-Eyes 'pool-equipped-pre-bridge'|Out-Host
function Read-Stance { Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json }
Assert-Equal (Read-Stance).stanceReady $true 'Felt or rail supports this bridge'
Assert-Equal (Read-Stance).stancePhase 0 'Touching shaft without left trigger leaves native controls'
Assert-Equal (Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json).shots 0 'Addressing without trigger does not count'
Send-XR @('trigger l .85');Start-Sleep -Milliseconds 500
Assert-Equal (Read-Stance).stancePhase 1 'Holding the left trigger enters adjustable stance'
if($Easy){
    $s=Get-Content "$script:Session\state.json" -Raw | ConvertFrom-Json
    $hand=$s.handL.pos;$angles=$s.handL.ypr
    Send-XR 'trigger r .92';Start-Sleep -Milliseconds 360
    Send-XR @(('hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 240' -f ($hand[0]-.20),$hand[1],$hand[2],$angles[0],$angles[1],$angles[2]))
    Start-Sleep -Milliseconds 500
    Assert-Equal (Read-Stance).stancePhase 0 'Easy cancels a charge when the left hand lifts with trigger held'
    Move-Bridge;Start-Sleep -Milliseconds 500
    Send-XR 'trigger r 0';Start-Sleep -Milliseconds 700
    Assert-Equal (Count-Shots) 0 'Returning the bridge cannot release an old Easy charge'
    Send-XR 'trigger r .90';Start-Sleep -Milliseconds 300
    Send-XR 'trigger l 0';Start-Sleep -Milliseconds 300
    Send-XR @('trigger l .86','trigger r 0');Start-Sleep -Milliseconds 1000
    Assert-Equal (Count-Shots) 0 'Releasing the left trigger while touching cancels Easy power'
    $health=Get-Native 'player.GetAV Health'
    Send-XR 'trigger r .25';Start-Sleep -Milliseconds 120
    Send-XR 'trigger r .60';Start-Sleep -Milliseconds 120
    Send-XR 'trigger r .98';Start-Sleep -Milliseconds 120
    Send-XR 'trigger r 0';Start-Sleep -Milliseconds 850
    Assert-Equal (Count-Shots) 1 'A fresh Easy stroke with the bridge held scores exactly once'
    Assert-Equal (Get-Native 'player.GetAV Health') $health 'Player health is unchanged after Easy follow-through'
    Save-Eyes 'pool-easy-supported-impact' | Out-Host
    Set-ShotMode $false
    return
}
Send-XR @('trigger r .8');Start-Sleep -Milliseconds 500
Assert-Equal (Read-Stance).stancePhase 2 'Trigger locks the shot line'
Assert-Equal (Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json).shots 0 'Trigger without a stroke cannot shoot'
$s=Get-Content "$script:Session\state.json" -Raw | ConvertFrom-Json
$hand=$s.handL.pos;$angles=$s.handL.ypr
Send-XR @(('hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 240' -f ($hand[0]-.20),$hand[1],$hand[2],$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 500
Assert-Equal (Read-Stance).stancePhase 0 'Lifting the left hand with the trigger held cancels the locked stroke'
Assert-Equal (Count-Shots) 0 'A lost bridge scores nothing'
Send-XR 'trigger r 0'
Move-Bridge;Start-Sleep -Milliseconds 500
Assert-Equal (Read-Stance).stancePhase 1 'Reacquiring the shaft while holding left trigger restores aim'
Send-XR 'trigger r .8';Start-Sleep -Milliseconds 420
Send-XR 'trigger l 0';Start-Sleep -Milliseconds 450
Assert-Equal (Read-Stance).stancePhase 0 'Releasing the left trigger while on the shaft cancels lock'
Assert-Equal (Count-Shots) 0 'A released left trigger scores nothing'
Send-XR @('trigger r 0','trigger l .85');Start-Sleep -Milliseconds 500
Send-XR 'trigger r .8';Start-Sleep -Milliseconds 420
Send-XR @('trigger r 0','btn b down');Start-Sleep -Milliseconds 600
Assert-Equal (Read-Stance).stancePhase 1 'Holding B unlocks once without leaving stance or match'
Send-XR @('btn b up');Start-Sleep -Milliseconds 240
Send-XR @('btn b press 180');Start-Sleep -Milliseconds 450
Assert-Equal (Read-Stance).stancePhase 0 'Second B leaves stance only'
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'B sequence preserves match while in stance'
Send-XR @('trigger l 0');Start-Sleep -Milliseconds 220
Send-XR @('trigger l .85');Start-Sleep -Milliseconds 450
Send-XR @('trigger r .8');Start-Sleep -Milliseconds 450
Send-XR @('trigger r 0');Start-Sleep -Milliseconds 200
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
$e=Get-PoolEquipment
$delta=@(0.,0.,0.);$error=0.
for($j=0;$j -lt 3;$j++){$delta[$j]=$w.tip[$j]-($e.items[8].tracking[$j]-.12*$w.axis[$j]);$error+=$delta[$j]*$delta[$j]}
Assert-Equal ([Math]::Sqrt($error) -lt .018) $true 'Two-hand bridge aims the real cue tip at the ball'
Save-Eyes 'pool-equipped-shot-address'|Out-Host
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
Assert-Equal $w.bridgeLatched $true 'Bridge remains engaged at the table'
$health=Get-Native 'player.GetAV Health'
if($Record){
    Send-XR 'video on'
    $gameSession = Get-Content "$script:Session\state.json" -Raw | ConvertFrom-Json
    $film = Join-Path $script:Repo "evidence\pool-stroke-$($gameSession.pid).mp4"
    $ready = [IO.Path]::ChangeExtension($film,'.ready.json')
    $filmArgs = @("`"$PSScriptRoot\record-eyes.py`"",'--pid',$gameSession.pid,'--out',"`"$film`"",'--eye','right','--fps','30','--seconds','8')
    $recorder = Start-Process python.exe -ArgumentList $filmArgs -WindowStyle Hidden -PassThru
    $deadline = [DateTime]::UtcNow.AddSeconds(12)
    while (!(Test-Path -LiteralPath $ready) -and !$recorder.HasExited -and [DateTime]::UtcNow -lt $deadline){ Start-Sleep -Milliseconds 100 }
    if (!(Test-Path -LiteralPath $ready)){throw 'Composed eye recorder was unavailable before the stroke'}
}
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$pos=$s.handR.pos;$angles=$s.handR.ypr;$axis=$w.axis
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 780" -f ($pos[0]-.14*$axis[0]),($pos[1]-.14*$axis[1]),($pos[2]-.14*$axis[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 1050
Save-Eyes 'pool-equipped-shot-backswing'|Out-Host
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 140" -f ($pos[0]+.17*$axis[0]),($pos[1]+.17*$axis[1]),($pos[2]+.17*$axis[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 850
Save-Eyes 'pool-equipped-shot-followthrough'|Out-Host
$match=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
$match|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\pool-equipment\equipped-shot-result.json"
Assert-Equal $match.shots 1 'Equipped cue drives one actual pool shot'
Assert-Equal (Get-Native 'player.GetAV Health') $health 'Player health is unchanged after physical follow-through'
if($Record){
    if(!$recorder.WaitForExit(15000) -or $recorder.ExitCode){throw 'Physical stroke recorder did not finish'}
    Send-XR 'video off'
    Write-Output "Actual physical stroke footage $film"
}
Assert-Equal (Read-Stance).stancePhase 2 'Completed stroke holds on the bridge until unlock'
Send-XR 'btn b press 180';Start-Sleep -Milliseconds 450
if((Read-Stance).stancePhase -eq 1){
 Send-XR @('btn b press 180');Start-Sleep -Milliseconds 450
 Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Post-shot B leaves stance only'
}
Send-XR @('btn b press 180');Start-Sleep -Milliseconds 600
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Exit after a real shot restores normal play'
Send-XR @('grip r 1');Start-Sleep -Milliseconds 350
Assert-Equal (Get-Addon).weaponHand -1 'Cue squeeze releases convenience hold to native TTR'
Send-XR @('grip r 0');Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'player.GetEquippedObject 5') 17222 'Native release keeps the cue in the weapon slot'
