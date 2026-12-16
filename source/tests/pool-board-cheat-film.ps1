. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'work\pool-cheat-film'
New-Item -ItemType Directory -Path $script:Guide -Force|Out-Null
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.7 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Combined QA\NVSE\Plugins\FilthyCasualPool.dll'
Load-PoolEquipment
Send-Game @('player.SetPos X 61','player.SetPos Y -144','player.SetPos Z 3457')|Out-Null
Send-XR @('head pose 0 .91 0 0 -8 0','hand r to grip .18 .46 -.25 0 10 0 600','hand l to grip -.20 .64 -.20 0 16 0 600')
Start-Sleep -Milliseconds 850
function Board {
 for($i=0;$i -lt 10;$i++){try{return Get-Content "$script:Session\pool-chalkboard.json" -Raw|ConvertFrom-Json}catch{Start-Sleep -Milliseconds 40}}
 throw 'Board diagnostics not available'
}
function Target([double]$x,[double]$y,[double]$z){
 return (& python "$PSScriptRoot\pool-board-target.py" $x $y $z)|ConvertFrom-Json
}
for($i=0;$i -lt 8;$i++){
 $a=Get-Addon;$p=Target 24 -153 3547
 $angle=[Math]::Atan2(-($p[0]-$a.nativeHeadTracking[0]),-($p[2]-$a.nativeHeadTracking[2]))*180/[Math]::PI
 if([Math]::Abs($angle) -lt 18){break}
 Send-XR "stick r $(-[Math]::Sign($angle)) 0";Start-Sleep -Milliseconds 190;Send-XR 'stick r center';Start-Sleep -Milliseconds 440
}
Pool-Look (Target 24 -152 3544) 850
Set-Content -LiteralPath "$script:Session\pool-chalkboard-fixture.txt" -Value 'sample-tallies' -Encoding ascii
Start-Sleep -Milliseconds 650
Assert-Equal ((Board).scores -join ',') '2,5' 'Sample match tally seeded only for cheat demonstration'
Assert-Equal (Board).sunnySlash 1 'Fifth mark crosses Sunnys four upright strokes'
function GripTool([string]$ref){
 $id=Get-Native $ref
 Send-XR @('grip r 0','hand r to grip .25 .52 -.18 8 8 0 550')
 Start-Sleep -Milliseconds 670
 $x=Get-Native "$ref.GetPos X";$y=Get-Native "$ref.GetPos Y";$z=Get-Native "$ref.GetPos Z"
 for($i=0;$i -lt 5;$i++){
  $cmd=& python "$PSScriptRoot\pool-board-tool.py" aim $x $y ($z+.6) 420
  if($LASTEXITCODE){throw 'Gravity glove cannot aim at tool'}
  Send-XR $cmd;Start-Sleep -Milliseconds 530
  $e=Get-PoolEquipment
  if($e.gloves[1].candidate -eq $id){break}
 }
 Send-XR 'grip r 1';Start-Sleep -Milliseconds 250
 $cmd=& python "$PSScriptRoot\pool-board-tool.py" pull $x $y $z 155
 if($LASTEXITCODE){throw 'Gravity glove pull outside reach'}
 Send-XR $cmd;Start-Sleep -Milliseconds 1600
 Assert-Equal (Board).held $id "Native grip owns $ref"
}
function Tool-Move([string]$kind,[double]$x,[double]$y,[double]$z,[int]$ms=700){
 $cmd=& python "$PSScriptRoot\pool-board-tool.py" $kind $x $y $z $ms
 if($LASTEXITCODE){throw 'Tool movement not reachable'}
 Send-XR $cmd;Start-Sleep -Milliseconds ($ms+140)
}
$script:events.Clear();Start-Take 'chalkboard-cheat' 65
try{
 Mark 'Score before the cheat';Start-Sleep -Milliseconds 700
 GripTool 'FCPoolEquipmentRef918'
 Mark 'Grip the eraser'
 Write-Host ("Board geometry before erase: " + ((Board).markProbe | ConvertTo-Json -Compress))
 Tool-Move 'eraser' 31 -144 3561
 Tool-Move 'eraser' 27 -144 3561
 for($i=0;$i -lt 6 -and (Board).sunnySlash;$i++){
  Tool-Move 'nudge-eraser' 23.4 -145 3561 320
 }
 Assert-Equal (Board).sunnySlash 0 'Native felt face erases a Sunny mark'
 Assert-Equal (Board).sunnyFirst 1 'Nearby Sunny tally remains legible'
 Assert-Equal ((Board).scores -join ',') '2,5' 'Erasing chalk leaves real rack totals unchanged'
 Mark 'Rub out the cross-stroke'
 Start-Sleep -Milliseconds 650
 Send-XR 'hand r to grip .22 .66 -.27 5 8 0 850'
 Start-Sleep -Milliseconds 950
 Send-XR 'grip r 0';Start-Sleep -Milliseconds 650
 Send-Game 'player.SetPos Y -129'|Out-Null
 Start-Sleep -Milliseconds 550
 $cx=Get-Native 'FCPoolEquipmentRef919.GetPos X'
 $cy=Get-Native 'FCPoolEquipmentRef919.GetPos Y'
 $cz=Get-Native 'FCPoolEquipmentRef919.GetPos Z'
 Pool-Look (Target $cx $cy $cz) 700
 for($i=0;$i -lt 4;$i++){
  $cx=Get-Native 'FCPoolEquipmentRef919.GetPos X'
  $cy=Get-Native 'FCPoolEquipmentRef919.GetPos Y'
  $cz=Get-Native 'FCPoolEquipmentRef919.GetPos Z'
  $cmd=& python "$PSScriptRoot\pool-board-tool.py" pickup $cx $cy $cz 370
  if($LASTEXITCODE){break}
  Send-XR $cmd;Start-Sleep -Milliseconds 450
 }
 Send-XR 'grip r 1';Start-Sleep -Milliseconds 550
 $chalkId=Get-Native 'FCPoolEquipmentRef919'
 if((Board).held -ne $chalkId){GripTool 'FCPoolEquipmentRef919'}
 Assert-Equal (Board).held $chalkId 'Native grip owns the white chalk'
 Mark 'Pick up white chalk'
 Pool-Look (Target 24 -145 3546) 750
 Tool-Move 'chalk' 32 -140 3555
 Tool-Move 'chalk' 25 -140 3555
 for($i=0;$i -lt 4 -and !(Board).contact;$i++){Tool-Move 'nudge-chalk' 23.5 -140 3555 320}
 for($i=1;$i -lt 12;$i++){Tool-Move 'nudge-chalk' 23.5 -140 (3555-$i*1.10) 270}
 Assert-Equal ((Board).manual -gt 0) $true 'Native chalk leaves a new hand-drawn mark'
 Assert-Equal ((Board).scores -join ',') '2,5' 'Drawing chalk leaves real rack totals unchanged'
 Mark 'Add a fake tally';Start-Sleep -Milliseconds 900
 Finish-Take
}finally{Stop-Take;Send-XR 'grip r 0'}
