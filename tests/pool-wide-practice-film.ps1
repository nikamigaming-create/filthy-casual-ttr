$check=Get-Content "$PSScriptRoot\pool-equip-check.ps1" -Raw
$end=$check.IndexOf("Send-XR @('hand r to grip .08")
if($end -lt 0){throw 'Reviewed cue setup boundary changed'}
$setup=$check.Substring(0,$end).Replace('$PSScriptRoot',$PSScriptRoot)
Invoke-Expression $setup
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'work\pool-wide-proof'
New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.7 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Combined QA\NVSE\Plugins\FilthyCasualPool.dll'

Send-Game @('player.SetPos X 208','player.SetPos Y -290','player.SetPos Z 3457')|Out-Null
Send-XR @('input clear','head to 0 1.1 -.55 0 -25 0 900','hand r to grip .08 .78 -.10 0 0 0 900','hand l to grip -.20 .78 -.25 0 0 0 900')
Start-Sleep -Milliseconds 1300
Send-Game @('player.SetPos X 208','player.SetPos Y -290','player.SetPos Z 3457')|Out-Null
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool remains active with the cue drawn at the table'
Send-Game @('CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 2000
Ensure-PoolGameplay
Start-Sleep -Milliseconds 500
Send-Game @('player.SetPos X 208','player.SetPos Y -290','player.SetPos Z 3457')|Out-Null
Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool survives a native dialogue interruption'
Face-PoolItem 8

$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 700
& python "$PSScriptRoot\pool-native-cue-fit.py"
if($LASTEXITCODE -ne 0){throw 'Native cue fit failed'}
for($i=0;$i -lt 2;$i++){Cue-Pose 'bridge' 'l'}
function Shot-Bridge([string]$mode){
 $pose=(& python "$PSScriptRoot\pool-weapon-pose.py" $mode .40)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Bridge controller fit failed'}
 $state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $reach=0.;for($j=0;$j -lt 3;$j++){$reach+=[Math]::Pow($pose.position[$j]-$state.head.pos[$j],2)}
 if($reach -gt .90*.90){throw 'Bridge target exceeds a natural arm reach; restage body'}
 Send-XR @(("hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 600" -f $pose.position[0],$pose.position[1],$pose.position[2],$pose.angles[0],$pose.angles[1],$pose.angles[2]))
 Start-Sleep -Milliseconds 850
}
for($i=0;$i -lt 3;$i++){Shot-Bridge 'bridge_place'}
Get-Content "$script:Session\pool-weapon.json" -Raw|Set-Content "$script:Repo\work\pool-equipment\pre-bridge.json"
Save-Eyes 'pool-equipped-pre-bridge'|Out-Host
function Read-Stance { Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json }
Assert-Equal (Read-Stance).stanceReady $true 'Felt or rail supports this bridge'
Assert-Equal ((Get-Native 'player.GetPos Z') -lt 3470) $true 'Player stays on the floor'
$script:events.Clear();Start-Take 'player-controls' 35
try {
Mark 'Bridge hand set'
Send-XR @('click r press 180');Start-Sleep -Milliseconds 500
Assert-Equal (Read-Stance).stancePhase 1 'Right click enters adjustable stance'
Send-XR @('trigger r .8');Start-Sleep -Milliseconds 500
Assert-Equal (Read-Stance).stancePhase 2 'Trigger locks the shot line'
Assert-Equal (Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json).shots 0 'Trigger without a stroke cannot shoot'
Send-XR @('trigger r 0');Mark 'Right trigger locks aim'
Finish-Take
}finally{Stop-Take}
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
$e=Get-PoolEquipment
$delta=@(0.,0.,0.);$error=0.
for($j=0;$j -lt 3;$j++){$delta[$j]=$w.tip[$j]-($e.items[8].tracking[$j]-.12*$w.axis[$j]);$error+=$delta[$j]*$delta[$j]}
Assert-Equal ([Math]::Sqrt($error) -lt .018) $true 'Two-hand bridge aims the real cue tip at the ball'
Send-Game @('sc_recording_camera_on','sc_rig_snapshot')|Out-Null
$wide=& python "$PSScriptRoot\pool-sunny-staging.py" wide
if($LASTEXITCODE){throw 'Wide camera fit failed'}
Send-XR $wide
Start-Sleep -Milliseconds 550
Assert-Equal (Get-Addon).headVisibility.killVisible 1 'Wide camera shows the player head'
$script:events.Clear();Start-Take 'wide-shot' 28
try {
Mark 'Right hand strokes'
Start-Sleep -Seconds 1

$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
Assert-Equal $w.bridgeLatched $true 'Bridge remains engaged at the table'
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$pos=$s.handR.pos;$angles=$s.handR.ypr;$axis=$w.axis
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 850" -f ($pos[0]-.10*$axis[0]),($pos[1]-.10*$axis[1]),($pos[2]-.10*$axis[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 1050
Mark 'Strike'
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 300" -f ($pos[0]+.30*$axis[0]),($pos[1]+.30*$axis[1]),($pos[2]+.30*$axis[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 850
Mark 'Balls roll'
$match=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
$match|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\pool-equipment\equipped-shot-result.json"
Assert-Equal $match.shots 1 'Equipped cue drives one actual pool shot'
Finish-Take
}finally{Stop-Take}
$script:events.Clear();Start-Take 'wide-walk' 24
try{
Mark 'B backs out'
if((Read-Stance).stancePhase -eq 1){
 Send-XR @('btn b press 180');Start-Sleep -Milliseconds 450
 Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Post-shot B leaves stance only'
}
Send-XR @('btn b press 180');Start-Sleep -Milliseconds 600
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Exit after a real shot restores normal play'
Mark 'Out of the match'
Send-XR @('head to 0 1.1 -.15 0 -16 0 1100');Start-Sleep -Milliseconds 1250
Send-XR 'stick l .54 0';Start-Sleep -Milliseconds 1150
Send-XR 'stick l center';Start-Sleep -Milliseconds 450
Mark 'Walk beside the table'
Finish-Take
}finally{Stop-Take}
Send-XR @('grip r 1');Start-Sleep -Milliseconds 350
Assert-Equal (Get-Addon).weaponHand -1 'Cue squeeze releases convenience hold to native TTR'
Send-XR @('grip r 0');Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'player.GetEquippedObject 5') 17222 'Native release keeps the cue in the weapon slot'
Send-XR 'spectator off';Send-Game 'sc_recording_camera_off'|Out-Null
