. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'work\pool-sunny-controls-take'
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
$script:events.Clear();Start-Take 'sunny-invite' 15
Mark 'Ask Sunny for a game'
$health=Get-Native 'player.GetAV Health';$sunnyHealth=Get-Native 'SunnyRef.GetAV Health'
Send-XR @('btn a press 200')
$limit=[DateTime]::UtcNow.AddSeconds(15)
do{Start-Sleep -Milliseconds 150;$active=Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$active -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $active 1 'Native Sunny dialogue starts this match'
try{Finish-Take}finally{Stop-Take}
Send-Game @('player.MoveTo 00107D7B 150 -20 -24')|Out-Null
Assert-Equal ((Get-Native 'player.GetPos Z') -lt 3470) $true 'Player starts on saloon floor'
Send-XR @('hand l to grip -.23 .68 -.02 0 28 -5 800','hand r to grip .23 .69 -.02 0 30 5 800');Start-Sleep -Milliseconds 1000
$e=Get-PoolEquipment;$op=Get-Content "$script:Session\pool-opponent.json" -Raw|ConvertFrom-Json
$t=@(0.,0.,0.);for($i=0;$i -lt 3;$i++){$t[$i]=.57*$op.look[$i]+.43*$e.items[8].tracking[$i]}
Pool-Look $t 900
function Match-State {
 for($j=0;$j -lt 8;$j++){try{return Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json}catch{Start-Sleep -Milliseconds 35}}
 throw 'No live pool state'
}
function Start-TableView([string]$Wall) {
 Send-Game @('sc_recording_camera_on','sc_rig_snapshot')|Out-Null
 $cmd=& python "$PSScriptRoot\pool-sunny-staging.py" $Wall
 if($LASTEXITCODE){throw 'Unable to frame both players'}
 Send-XR $cmd
 Start-Sleep -Milliseconds 450
 Assert-Equal (Get-Addon).headVisibility.killVisible 1 'Head restored for outside camera'
}
function End-TableView {
 Send-XR 'spectator off';Send-Game 'sc_recording_camera_off'|Out-Null
}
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
}finally{Stop-Take;End-TableView}
# Select through the very same wheel as normal play. No mode/rules reset.
$begin=$check.IndexOf("function Draw-PoolCue {")
$end=$check.IndexOf("Send-XR @('hand r to grip .08")
Invoke-Expression ($check.Substring($begin,$end-$begin).Replace('$PSScriptRoot',$PSScriptRoot))
$pidNow=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
function Address-LiveShot([double]$Lean) {
 $p=(& python "$PSScriptRoot\pool-sunny-staging.py" shot)|ConvertFrom-Json
 if($LASTEXITCODE){throw 'No playable live target'}
 Write-Host ("Aiming at ball {0}, pocket {1}, {2}" -f $p.object,$p.pocket,$p.kind)
 Send-XR @('input clear',("head to 0 1.1 {0:F4} 0 -25 0 1000" -f (-$Lean)),'hand r to grip .08 .78 -.10 0 0 0 1000','hand l to grip -.20 .78 -.25 0 0 0 1000')
 Start-Sleep -Milliseconds 1200
 Send-Game @(("player.SetPos X {0:F4}" -f $p.address[0]),("player.SetPos Y {0:F4}" -f $p.address[1]),'player.SetPos Z 3457','CloseAllMenus')|Out-Null
 Start-Sleep -Milliseconds 1000
 $floor=Get-Native 'player.GetPos Z'
 Assert-Equal ($floor -gt 3454 -and $floor -lt 3470) $true 'Player is on saloon floor before taking the shot'
 Ensure-PoolGameplay;Face-PoolItem 8
 $e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 650
 @{pid=$pidNow;worldAxis=$p.axis;ball=$p.object;pocket=$p.pocket;kind=$p.kind}|ConvertTo-Json|Set-Content "$script:Guide\shot-plan.json"
 & python "$PSScriptRoot\pool-native-cue-fit.py" "$script:Guide\shot-plan.json"
 if($LASTEXITCODE -ne 0){throw 'Natural match address failed'}
}
function Shoot-Prepared([string]$Take,[bool]$Outside) {
Address-LiveShot .57
for($i=0;$i -lt 2;$i++){Cue-Pose 'bridge' 'l'}
function Match-Bridge([double]$Along) {
 $pose=(& python "$PSScriptRoot\pool-weapon-pose.py" bridge_place $Along)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Bridge pose failed'}
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $reach=0.;for($j=0;$j -lt 3;$j++){$reach+=[Math]::Pow($pose.position[$j]-$s.head.pos[$j],2)}
 if($reach -gt .9*.9){throw ('Match bridge exceeds natural reach: head={0} bridge={1} dist={2:F3}' -f ($s.head.pos -join ','),($pose.position -join ','),[Math]::Sqrt($reach))}
 Send-XR @(("hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 700" -f $pose.position[0],$pose.position[1],$pose.position[2],$pose.angles[0],$pose.angles[1],$pose.angles[2]));Start-Sleep -Milliseconds 900
}
$startPose=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
foreach($along in .54,.63,.72,.81,.90){
 try {for($i=0;$i -lt 3;$i++){Match-Bridge $along}} catch {Write-Host $_;break}
 $w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
 $drift=0.;for($j=0;$j -lt 3;$j++){
  $drift += [Math]::Pow(($w.bridgeSocket[$j]-$startPose.rearSocket[$j])-$along*$startPose.axis[$j],2)
 }
 Write-Host ("Bridge distance {0} local {1} error {2:F3}" -f $along,($w.bridgeTableLocal -join ','),[Math]::Sqrt($drift))
 if($w.stanceReady -and $drift -lt .0009){break}
}
Assert-Equal (Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json).stanceReady $true 'Bridge is in range'
if(!$Outside){$script:events.Clear();Start-Take 'player-controls' 22;Mark 'Bridge hand set'}
Send-XR @('click r press 180');Start-Sleep -Milliseconds 750
Send-XR @('trigger r .8');Start-Sleep -Milliseconds 400
Send-XR @('trigger r 0');Start-Sleep -Milliseconds 300
Assert-Equal (Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json).stancePhase 2 'Shot line locked'
if(!$Outside){Mark 'Right trigger locks aim';try{Finish-Take}finally{Stop-Take}}
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
Assert-Equal $w.bridgeLatched $true 'Player engages the real sliding bridge'
$before=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
Assert-Equal $before.turn 0 'Player still owns this turn'
Assert-Equal $before.equipmentPause 0 'Bridge squeeze does not pause play or prepare a ball pickup'
$e=Get-PoolEquipment;$error=0.
for($j=0;$j -lt 3;$j++){$error+=[Math]::Pow($w.tip[$j]-($e.items[8].tracking[$j]-.12*$w.axis[$j]),2)}
Assert-Equal ([Math]::Sqrt($error) -lt .018) $true 'Actual cue tip addresses the current ball'
Save-Eyes ($Take+'-vr-address')|Out-Host
if($Outside){Start-TableView 'wide'}
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$pos=$s.handR.pos;$angles=$s.handR.ypr;$axis=$w.axis
function Stroke([double]$Distance,[int]$Duration){
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} {6}" -f ($pos[0]+$Distance*$axis[0]),($pos[1]+$Distance*$axis[1]),($pos[2]+$Distance*$axis[2]),$angles[0],$angles[1],$angles[2],$Duration))
 Start-Sleep -Milliseconds ($Duration+300)
}
$script:events.Clear();Start-Take $Take 60
try{
 Mark 'Your shot in the same match';Start-Sleep -Seconds 2
 Stroke -.055 760;Stroke 0 890
 Start-Sleep -Milliseconds 700
 Stroke -.14 1000;Start-Sleep -Milliseconds 500
 Mark 'Strike'
 foreach($swing in .30,.38){
  Stroke $swing 240
  Start-Sleep -Milliseconds 250
  $immediate=Match-State
  if($immediate.shots -gt $before.shots){break}
  Stroke -.12 800
 }
 Assert-Equal $immediate.shots ($before.shots+1) 'The deliberate forward stroke registers before recovery'
 Start-Sleep -Milliseconds 250
 $after=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
 Assert-Equal $after.shots ($before.shots+1) 'Player makes exactly one physical stroke in the same Sunny match'
 $object=(Get-Content "$script:Guide\shot-plan.json" -Raw|ConvertFrom-Json).ball
 $move=0.;for($j=0;$j -lt 2;$j++){$move += [Math]::Pow($after.balls[$object][$j]-$before.balls[$object][$j],2)}
 Assert-Equal (([Math]::Sqrt($move) -gt 20.) -or $after.balls[$object][4] -eq 0) $true 'Target object ball moves visibly or drops into a pocket'
 $after|ConvertTo-Json -Depth 8|Set-Content "$script:Guide\player-result.json"
 Mark 'Balls roll'
 # Drop the hands back to the sides and raise the view at human speed.
 $h=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 Send-XR @(('hand l to grip -.20 .73 {0:F4} 0 35 -6 900' -f ($h.head.pos[2]+.16)),('hand r to grip .24 .76 {0:F4} 5 40 8 1000' -f ($h.head.pos[2]+.10)))
 Start-Sleep -Milliseconds 900
 Send-XR 'head to 0 1.10 -.28 0 -13 0 1150'
 Start-Sleep -Seconds 2
 Finish-Take
}finally{Stop-Take;if($Outside){End-TableView}}
 Assert-Equal (Get-Native 'player.GetDead') 0 'Player survives the physical cue stroke'
 Assert-Equal (Get-Native 'player.GetAV Health') $health 'Pool cue does not damage the player'
 Assert-Equal (Get-Native 'SunnyRef.GetAV Health') $sunnyHealth 'Pool cue does not damage Sunny'
}
Shoot-Prepared 'player-one' $false
function Wait-MyTurn([string]$Take) {
 $st=Match-State
 if($st.turn -eq 0 -and !$st.moving){return}
 Start-TableView 'wide'
 $script:events.Clear();Start-Take $Take 48
 try{
  Mark 'Wait for the next turn'
  $limit=[DateTime]::UtcNow.AddSeconds(35)
  do {Start-Sleep -Milliseconds 250;$st=Match-State} while(($st.moving -or $st.turn -ne 0) -and [DateTime]::UtcNow -lt $limit)
  Assert-Equal $st.turn 0 'The player has the next turn'
  Mark 'Player turn';Finish-Take
 }finally{Stop-Take;End-TableView}
}
try {
 Wait-MyTurn 'sunny-reply'
 Shoot-Prepared 'player-two' $true
 Wait-MyTurn 'sunny-last'
} catch {Write-Output ('Extra turn: '+$_);Stop-Take;End-TableView}
$script:events.Clear();Start-Take 'leave-and-walk' 22
try{
 Mark 'B backs out'

if((Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json).stancePhase -ne 0){Send-XR 'btn b press 180';Start-Sleep -Milliseconds 500}
Send-XR @('input clear','btn b press 180');Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Recorded match exits to native play'
Assert-Equal (Get-Native 'player.GetEquippedObject 5') 17222 'Pool exit keeps the cue selected'
Mark 'Out of the match'
Send-XR 'head to 0 1.10 -.12 0 -10 0 700'
Start-Sleep -Milliseconds 750
Send-XR 'stick l .6 0';Start-Sleep -Milliseconds 1050
Send-XR 'stick l center';Start-Sleep -Milliseconds 450
Mark 'Walk beside the table'
Finish-Take
}finally{Stop-Take}
@{pid=$pidNow;pass=$true;afterShots=(Match-State).shots;nativeDialogueStarted=$true;nativeBridge=$true;exited=$true;poolSHA256=(Get-FileHash $script:CaptureAddonPath).Hash}|ConvertTo-Json|Set-Content "$script:Guide\acceptance.json"
