. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'work\pool-smart-film'
New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.7 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Combined QA\NVSE\Plugins\FilthyCasualPool.dll'
$check=Get-Content "$PSScriptRoot\pool-equip-check.ps1" -Raw
$functions=$check.Substring(0,$check.IndexOf('Load-PoolEquipment')).Replace('$PSScriptRoot',$PSScriptRoot)
Invoke-Expression $functions
Load-PoolEquipment
Send-Game @('Call ({ref cue} => player.AddItem cue 1) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "800")')|Out-Null
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'player.GetEquippedObject 5') 17222 'Rack cue is a selected native weapon'
Send-Game @('player.MoveTo 00104E85 0 100 0','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('expr SunnyRef.Activate player')|Out-Null
Start-Sleep -Seconds 6
$a=Get-Addon;Pool-Look $a.speakerTracking 700
Save-Eyes 'pool-equipped-sunny-invite'|Out-Host
Send-XR @('btn a press 200')
$limit=[DateTime]::UtcNow.AddSeconds(15)
do{Start-Sleep -Milliseconds 150;$active=Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$active -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $active 1 'Native Sunny dialogue starts this match'
Send-Game @('player.MoveTo 00107D7B 150 0 -24')|Out-Null
Send-XR @('hand l to grip -.25 .10 -.10 0 30 0 800','hand r to grip .25 .10 -.10 0 30 0 800');Start-Sleep -Milliseconds 1000
$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 900
$script:events.Clear();Start-Take 'sunny-equipped' 65
try{
 Mark 'Sunny takes the opening shot'
 $limit=[DateTime]::UtcNow.AddSeconds(45)
 do{Start-Sleep -Milliseconds 250;$m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json}while(($m.shots -lt 1 -or $m.moving -or $m.turn -ne 0) -and [DateTime]::UtcNow -lt $limit)
 Assert-Equal ($m.shots -ge 1) $true 'Sunny takes a real shot'
 Assert-Equal $m.turn 0 'This match advances to the player'
 $m|ConvertTo-Json -Depth 8|Set-Content "$script:Guide\sunny-result.json"
 Save-Eyes 'pool-equipped-sunny-result'|Out-Host
 Mark 'Your turn';Start-Sleep -Seconds 2;Finish-Take
}finally{Stop-Take}
# Frame the running match from a separate spectator view, without moving the avatar.
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
$e=Get-PoolEquipment
$look=@(0.,0.,0.);for($j=0;$j -lt 3;$j++){$look[$j]=($e.items[8].tracking[$j]+$e.items[10].tracking[$j])/2.}
$d=@(0.,0.,0.);for($j=0;$j -lt 3;$j++){$d[$j]=$look[$j]-$s.head.pos[$j]}
$n=[Math]::Sqrt($d[0]*$d[0]+$d[2]*$d[2]);if($n -lt .05){throw 'No table bearing'}
$x=$s.head.pos[0]-1.24*$d[2]/$n+.53*$d[0]/$n;$z=$s.head.pos[2]+1.24*$d[0]/$n+.53*$d[2]/$n;$y=$s.head.pos[1]+.38
$dx=$look[0]-$x;$dy=$look[1]-$y;$dz=$look[2]-$z
$yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI;$pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
$script:events.Clear();Start-Take 'table-side' 16
try{
 Mark 'Switch to table camera';Send-Game 'sc_recording_camera_on'|Out-Null
 Send-XR @(('spectator to {0:F4} {1:F4} {2:F4} {3:F4} {4:F4} 0 1400' -f $x,$y,$z,$yaw,$pitch));Start-Sleep -Milliseconds 1700
 Save-Eyes 'pool-sunny-table-side'|Out-Host
 Assert-Equal (Get-Addon).headVisibility.killVisible 1 'External camera requests the normal head'
 (Get-Addon).headVisibility|ConvertTo-Json|Set-Content "$script:Guide\table-head.json"
 Mark 'Table camera settled';Start-Sleep -Seconds 4;Finish-Take
}finally{Send-XR @('spectator off');Send-Game 'sc_recording_camera_off'|Out-Null;Stop-Take}
Start-Sleep -Milliseconds 450
Assert-Equal (Get-Addon).headVisibility.killVisible 0 'Head is hidden after return to first-person VR'
# Select through the very same wheel as normal play. No mode/rules reset.
$begin=$check.IndexOf("function Draw-PoolCue {")
$end=$check.IndexOf("Send-XR @('hand r to grip .08")
Invoke-Expression ($check.Substring($begin,$end-$begin).Replace('$PSScriptRoot',$PSScriptRoot))
$e=Get-PoolEquipment;$ball=$e.items[8].world
$rails=@(
 @{name='west';distance=$ball[0]-146.;axis=@(1.,0.,0.)},
 @{name='east';distance=270.-$ball[0];axis=@(-1.,0.,0.)},
 @{name='south';distance=$ball[1]+283.;axis=@(0.,1.,0.)},
 @{name='north';distance=-53.-$ball[1];axis=@(0.,-1.,0.)}
)
$rail=@($rails|Where-Object {$_.distance -ge 60}|Sort-Object distance)[0]
if(!$rail){throw 'No natural cloth bridge approach'}
$bodyDistance=[Math]::Max(126.,$rail.distance+25.);$headLean=.53
Send-XR @('input clear',("head to 0 1.1 {0:F4} 0 -25 0 1000" -f (-$headLean)),'hand r to grip .08 .78 -.10 0 0 0 1000','hand l to grip -.20 .78 -.25 0 0 0 1000');Start-Sleep -Milliseconds 1300
# SetPos is the native head reference; the55cm head lean leaves the body
# outside the rail. Match data and all equipment remain untouched.
Send-Game @(("player.SetPos X {0:F4}" -f ($ball[0]-$rail.axis[0]*63.)),("player.SetPos Y {0:F4}" -f ($ball[1]-$rail.axis[1]*63.)),'player.SetPos Z 3457','CloseAllMenus')|Out-Null
Start-Sleep -Seconds 2
Ensure-PoolGameplay;Face-PoolItem 8
$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 800
$pidNow=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
@{pid=$pidNow;worldAxis=$rail.axis;rail=$rail.name}|ConvertTo-Json|Set-Content "$script:Guide\shot-plan.json"
& python "$PSScriptRoot\pool-native-cue-fit.py" "$script:Guide\shot-plan.json"
if($LASTEXITCODE -ne 0){throw 'Natural match address failed'}
for($i=0;$i -lt 2;$i++){Cue-Pose 'bridge' 'l'}
function Match-Bridge {
 $pose=(& python "$PSScriptRoot\pool-weapon-pose.py" bridge_place .40)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Bridge pose failed'}
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $reach=0.;for($j=0;$j -lt 3;$j++){$reach+=[Math]::Pow($pose.position[$j]-$s.head.pos[$j],2)}
 if($reach -gt .9*.9){throw ('Match bridge exceeds natural reach: head={0} bridge={1} dist={2:F3}' -f ($s.head.pos -join ','),($pose.position -join ','),[Math]::Sqrt($reach))}
 Send-XR @(("hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 700" -f $pose.position[0],$pose.position[1],$pose.position[2],$pose.angles[0],$pose.angles[1],$pose.angles[2]));Start-Sleep -Milliseconds 900
}
for($i=0;$i -lt 3;$i++){Match-Bridge}
Assert-Equal (Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json).stanceReady $true 'Bridge is in range'
Send-XR @('click r press 180');Start-Sleep -Milliseconds 500
Send-XR @('trigger r .8');Start-Sleep -Milliseconds 400
Send-XR @('trigger r 0');Start-Sleep -Milliseconds 300
Assert-Equal (Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json).stancePhase 2 'Shot line locked'
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
Assert-Equal $w.bridgeLatched $true 'Player engages the real sliding bridge'
$before=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
Assert-Equal $before.turn 0 'Player still owns this turn'
Assert-Equal $before.equipmentPause 0 'Bridge squeeze does not pause play or prepare a ball pickup'
$e=Get-PoolEquipment;$error=0.
for($j=0;$j -lt 3;$j++){$error+=[Math]::Pow($w.tip[$j]-($e.items[8].tracking[$j]-.12*$w.axis[$j]),2)}
Assert-Equal ([Math]::Sqrt($error) -lt .018) $true 'Actual cue tip addresses the current ball'
Save-Eyes 'pool-equipped-match-address'|Out-Host
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$pos=$s.handR.pos;$angles=$s.handR.ypr;$axis=$w.axis
function Stroke([double]$Distance,[int]$Duration){
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} {6}" -f ($pos[0]+$Distance*$axis[0]),($pos[1]+$Distance*$axis[1]),($pos[2]+$Distance*$axis[2]),$angles[0],$angles[1],$angles[2],$Duration))
 Start-Sleep -Milliseconds ($Duration+300)
}
$script:events.Clear();Start-Take 'player-equipped' 40
try{
 Mark 'Your shot in the same match';Start-Sleep -Seconds 2
 Stroke -.08 1000;Stroke 0 1100
 Start-Sleep -Milliseconds 700
 Stroke -.14 1000;Start-Sleep -Milliseconds 500
 Mark 'Strike';Stroke .34 400
 Start-Sleep -Milliseconds 250
 $immediate=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
 Assert-Equal $immediate.shots ($before.shots+1) 'The deliberate forward stroke registers before recovery'
 Save-Eyes 'pool-equipped-match-followthrough'|Out-Host
 Start-Sleep -Seconds 2
 $after=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
 Assert-Equal $after.shots ($before.shots+1) 'Player makes exactly one physical stroke in the same Sunny match'
 $after|ConvertTo-Json -Depth 8|Set-Content "$script:Guide\player-result.json"
 Mark 'Balls roll';Start-Sleep -Seconds 4
 Finish-Take
}finally{Stop-Take}
if((Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json).stancePhase -ne 0){Send-XR 'btn b press 180';Start-Sleep -Milliseconds 500}
Send-XR @('input clear','btn b press 180');Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Recorded match exits to native play'
Assert-Equal (Get-Native 'player.GetEquippedObject 5') 17222 'Pool exit keeps the cue selected'
@{pid=$pidNow;pass=$true;beforeShots=$before.shots;afterShots=$after.shots;nativeDialogueStarted=$true;nativeBridge=$true;exited=$true;poolSHA256=(Get-FileHash $script:CaptureAddonPath).Hash}|ConvertTo-Json|Set-Content "$script:Guide\acceptance.json"
