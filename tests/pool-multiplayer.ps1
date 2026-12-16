. "$PSScriptRoot\pool-equipment-helpers.ps1"
function Match {Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json}
$check=Get-Content "$PSScriptRoot\pool-equip-check.ps1" -Raw
$functions=$check.Substring(0,$check.IndexOf('Load-PoolEquipment')).Replace('$PSScriptRoot',$PSScriptRoot)
Invoke-Expression $functions
Load-PoolEquipment

# Start 2-Player Match (Multiplayer) via table menu option 2
Send-Game @('Call ({ref t} => t.Activate player) (StringToRef "00107D7B")')|Out-Null
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'MenuMode') 1 'Table presents mode choice including Multiplayer'
Send-Game @('CloseAllMenus','Call (CompileScript "FilthyCasualPool/ChooseMode.txt") 2')|Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Multiplayer pool mode starts'
$m=Match
Assert-Equal $m.mode 4 'Multiplayer mode is mode 4'
Assert-Equal $m.turn 0 'Player 1 starts on the break'
Assert-Equal $m.breakShot 1 'Multiplayer starts with an official break shot'
Assert-Equal ((Get-Native 'player.GetItemCount 00004346') -ge 1) $true 'Pool Cue is automatically provided in inventory'

# Draw Pool Cue from the weapon wheel
$begin=$check.IndexOf("function Draw-PoolCue {")
$end=$check.IndexOf("Send-XR @('hand r to grip .08")
Invoke-Expression ($check.Substring($begin,$end-$begin).Replace('$PSScriptRoot',$PSScriptRoot))

# Player 1 break shot at the head spot
Send-Game @('player.SetPos X 208','player.SetPos Y -290','player.SetPos Z 3457')|Out-Null
Send-XR @('input clear','head to 0 .65 -.55 0 -25 0 900','hand r to grip .08 .30 -.10 0 0 0 900','hand l to grip -.20 .30 -.25 0 0 0 900')
Start-Sleep -Milliseconds 1300
Send-Game @('CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 1500
Ensure-PoolGameplay
Send-Game @('player.SetPos X 208','player.SetPos Y -290','player.SetPos Z 3457')|Out-Null
Start-Sleep -Milliseconds 800
Face-PoolItem 8
$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 700
& python "$PSScriptRoot\pool-native-cue-fit.py"
if($LASTEXITCODE -ne 0){throw 'Player 1 cue fit failed'}
for($i=0;$i -lt 2;$i++){Cue-Pose 'bridge' 'l'}
function MP-Bridge {
 $pose=(& python "$PSScriptRoot\pool-weapon-pose.py" bridge_place .70)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Bridge fit failed'}
 Send-XR @(("hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 600" -f $pose.position[0],$pose.position[1],$pose.position[2],$pose.angles[0],$pose.angles[1],$pose.angles[2]))
 Start-Sleep -Milliseconds 800
}
for($i=0;$i -lt 3;$i++){MP-Bridge}
Send-XR @('trigger l .85');Start-Sleep -Milliseconds 500
Send-XR @('trigger r .8');Start-Sleep -Milliseconds 350
Send-XR @('trigger r 0');Start-Sleep -Milliseconds 200
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
Assert-Equal $w.bridgeLatched $true 'Player 1 bridge latched for break'
Save-Eyes 'pool-multiplayer-p1-break'|Out-Host
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$pos=$s.handR.pos;$angles=$s.handR.ypr;$axis=$w.axis
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 800" -f ($pos[0]-.10*$axis[0]),($pos[1]-.10*$axis[1]),($pos[2]-.10*$axis[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 1000
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 300" -f ($pos[0]+.20*$axis[0]),($pos[1]+.20*$axis[1]),($pos[2]+.20*$axis[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 800
Send-XR @('trigger l 0')
$limit=[DateTime]::UtcNow.AddSeconds(20)
do{Start-Sleep -Milliseconds 250;$m=Match}while(($m.shots -lt 1 -or $m.moving -or $m.shotPending) -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $m.shots 1 'Player 1 break stroke executes and resolves'
Assert-Equal $m.actorStarted 0 'Sunny AI never intervenes in 2-Player Multiplayer mode'
Assert-Equal $m.turn 1 'Turn advances to Player 2 after open break'

# Player 2 turn (turn == 1 in mode == 4)
$e=Get-PoolEquipment;$ball=$e.items[8].world
$rails=@(
 @{name='west';distance=$ball[0]-146.;axis=@(1.,0.,0.)},
 @{name='east';distance=270.-$ball[0];axis=@(-1.,0.,0.)},
 @{name='south';distance=$ball[1]+283.;axis=@(0.,1.,0.)},
 @{name='north';distance=-53.-$ball[1];axis=@(0.,-1.,0.)}
)
$rail=@($rails|Where-Object {$_.distance -ge 60}|Sort-Object distance)[0]
$bodyDistance=[Math]::Max(106.5,$rail.distance+25.);$headLean=($bodyDistance-68.)/70.
Send-XR @('input clear',("head to 0 .55 {0:F4} 0 -25 0 900" -f (-$headLean)),'hand r to grip .08 .30 -.10 0 0 0 900','hand l to grip -.20 .30 -.25 0 0 0 900')
Start-Sleep -Milliseconds 1200
Send-Game @(("player.SetPos X {0:F4}" -f ($ball[0]-$rail.axis[0]*68.)),("player.SetPos Y {0:F4}" -f ($ball[1]-$rail.axis[1]*68.)),'player.SetPos Z 3457','CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 1500
Ensure-PoolGameplay;Face-PoolItem 8
$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 700
$pidNow=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$planFile="$script:Repo\work\pool-equipment\mp-p2-plan.json"
@{pid=$pidNow;worldAxis=$rail.axis;rail=$rail.name}|ConvertTo-Json|Set-Content $planFile
& python "$PSScriptRoot\pool-native-cue-fit.py" $planFile
if($LASTEXITCODE -ne 0){throw 'Player 2 cue fit failed'}
for($i=0;$i -lt 2;$i++){Cue-Pose 'bridge' 'l'}
for($i=0;$i -lt 3;$i++){MP-Bridge}
Send-XR @('trigger l .85');Start-Sleep -Milliseconds 500
Send-XR @('trigger r .8');Start-Sleep -Milliseconds 350
Send-XR @('trigger r 0');Start-Sleep -Milliseconds 200
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
Assert-Equal $w.bridgeLatched $true 'Player 2 engages sliding bridge on turn 1'
Save-Eyes 'pool-multiplayer-p2-turn'|Out-Host
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$pos=$s.handR.pos;$angles=$s.handR.ypr;$axis=$w.axis
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 800" -f ($pos[0]-.10*$axis[0]),($pos[1]-.10*$axis[1]),($pos[2]-.10*$axis[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 1000
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 300" -f ($pos[0]+.20*$axis[0]),($pos[1]+.20*$axis[1]),($pos[2]+.20*$axis[2]),$angles[0],$angles[1],$angles[2]))
Start-Sleep -Milliseconds 800
$after=Match
Assert-Equal $after.shots 2 'Player 2 physical stroke executes on turn 1 in Multiplayer mode'
Send-XR @('trigger l 0','btn b press 180');Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Multiplayer match exits cleanly with B'
