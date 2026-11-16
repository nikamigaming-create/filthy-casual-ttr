# Native left gravity pickup, shared rear-shaft grip, then left-hand release.
. "$PSScriptRoot\pool-equipment-helpers.ps1"
$transferPid=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$transferDeadline=[DateTime]::UtcNow.AddSeconds(90)
$report=[ordered]@{pid=$transferPid;pass=$false;steps=@();error=$null}
# Source cue axis is measured from the actual owned mesh. Catch15gu nearer
# the tip than the old80gu point: native palm then lands near Sunny's rear grip.
$rearDistanceGameUnits=65.
$rearLocal=@((-.998499456755*$rearDistanceGameUnits),0.,(-.015941106+.054761618491*$rearDistanceGameUnits))
$report.requestedRearDistanceGameUnits=$rearDistanceGameUnits
$report.requestedRearLocalPoint=$rearLocal

function Check-Transfer {
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 if($s.pid -ne $transferPid -or !$s.sessionRunning -or [DateTime]::UtcNow -gt $transferDeadline){throw 'Transfer session ended or exceeded90s'}
 return $s
}
function Move-TransferHand([string]$Hand,[double[]]$Position,[double[]]$Angles,[int]$Duration=650){
 $s=Check-Transfer;$dist=0.;for($j=0;$j -lt 3;$j++){$dist+=[Math]::Pow($Position[$j]-$s.head.pos[$j],2)}
 if([Math]::Sqrt($dist) -gt .90 -or [Math]::Abs($Position[0]) -gt .65 -or $Position[2] -lt -.9 -or $Position[2] -gt .1){throw 'Native transfer target exceeds natural reach'}
 Send-XR @(("hand {0} to grip {1:F5} {2:F5} {3:F5} {4:F3} {5:F3} {6:F3} {7}" -f $Hand,$Position[0],$Position[1],$Position[2],$Angles[0],$Angles[1],$Angles[2],$Duration));Start-Sleep -Milliseconds ($Duration+120)
}
try {
 Send-XR @('grip l 0','grip r 0','trigger l 0','trigger r 0')
 Send-Game @('player.SetPos X 440','player.SetPos Y -580','player.SetPos Z 3457','player.SetWeaponOut 0')|Out-Null
 Send-XR @('head to 0 1.1 0 0 -25 0 700','hand l to grip -.20 .65 -.45 0 40 0 700','hand r to grip .25 .50 -.20 0 0 0 700');Start-Sleep -Milliseconds 850
 Send-Game @('CloseAllMenus')|Out-Null;Start-Sleep -Milliseconds 650;Assert-Equal (Get-Native 'MenuMode') 0 'Native gameplay accepts transfer controls'|Out-Host
 Face-PoolItem 0;$e=Get-PoolEquipment;Pool-Look $e.items[0].tracking 650|Out-Null
 for($i=0;$i -lt 6;$i++){
  Get-Addon|Out-Null
  $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" aim --item 0 --hand L --max-angle 45)|ConvertFrom-Json
  if($LASTEXITCODE -ne 0){throw 'Left native gravity aim unavailable'}
  Move-TransferHand l $fit.keep_position $fit.target_ypr 450
  if($fit.axis_error_degrees -lt 2){break}
 }
 Send-XR @('grip l 1');Start-Sleep -Milliseconds 400
 $e=Get-PoolEquipment;$s=Check-Transfer;$ray=$e.gloves[0]
 if(!$ray.valid){throw 'Current native glove ray absent'}
 $p=$s.handL.pos;$f=$ray.forward
 Move-TransferHand l @(($p[0]-.1*$f[0]),($p[1]-.1*$f[1]),($p[2]-.1*$f[2])) $s.handL.ypr 70
 for($i=0;$i -lt 30;$i++){Start-Sleep -Milliseconds 150;$e=Get-PoolEquipment;$held=@(0..3|Where-Object {($e.items[$_].held -band 1) -ne 0});if($held.Count){break}}
 Assert-Equal $held.Count 1 'Left gravity glove catches one real cue'|Out-Host
 $cue=[int]$held[0];$report.cue=$cue;$report.reference=$e.items[$cue].ref
 # Face forward and lift the cue clear of every support before the hand transfer.
 $s=Check-Transfer;Move-TransferHand l @(-.20,.65,-.40) $s.handL.ypr 800
 for($i=0;$i -lt 7;$i++){
  $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" align --cue $cue --hand L --axis -1 0 0 --max-angle 35)|ConvertFrom-Json
  if($LASTEXITCODE -ne 0){throw 'Visible left-held cue unavailable'}
  if($fit.axis_error_degrees -lt 2){break}
  Move-TransferHand l $fit.keep_position $fit.target_ypr 500
 }
 Assert-Equal ($fit.axis_error_degrees -lt 3) $true 'Cue rests horizontally across the two hands'|Out-Host
 $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" point --item $cue --local-point $rearLocal[0] $rearLocal[1] $rearLocal[2])|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Visible rear-shaft point unavailable'}
 Pool-Look $fit.target_tracking 650|Out-Null
 # Approach from above while the other hand owns the real cue, without table collision.
 foreach($height in @(.14,.035)){
  if($height -lt .1){Send-XR @('grip r 1');Start-Sleep -Milliseconds 80}
  for($i=0;$i -lt 9;$i++){
   $e=Get-PoolEquipment;if(($e.items[$cue].held -band 2) -ne 0){break}
   $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" point --item $cue --local-point $rearLocal[0] $rearLocal[1] $rearLocal[2])|ConvertFrom-Json
   if($LASTEXITCODE -ne 0){throw 'Rear point lost during transfer'}
   $a=Get-Addon;$s=Check-Transfer;$t=$fit.target_tracking;$target=@($t[0],($t[1]+$height),$t[2]);$d=@(0.,0.,0.);$n=0.
   for($j=0;$j -lt 3;$j++){$d[$j]=$target[$j]-$a.nativeGripTracking[1][$j];$n+=$d[$j]*$d[$j]};$n=[Math]::Sqrt($n)
   $report.steps+=,@{target=$target;nativeGrip=$a.nativeGripTracking[1];raw=$s.handR.pos;gap=$n;held=$e.items[$cue].held}
   if($n -lt .01){break};$gain=[Math]::Min(.8,.10/[Math]::Max(.0001,$n));$p=$s.handR.pos
   Move-TransferHand r @(($p[0]+$gain*$d[0]),($p[1]+$gain*$d[1]),($p[2]+$gain*$d[2])) @(0,-65,0) 450
  }
 }
 Start-Sleep -Milliseconds 500;$e=Get-PoolEquipment
 Assert-Equal $e.items[$cue].held 3 'Both native hands own the same real cue'|Out-Host
 Save-Eyes 'pool-cue-shared-rear-grip'|Out-Host
 Send-XR @('grip l 0');Start-Sleep -Milliseconds 500
 $e=Get-PoolEquipment;Assert-Equal $e.items[$cue].held 2 'Left release leaves the same cue in the right hand'|Out-Host
 $a=Get-Addon;$gap=0.;for($j=0;$j -lt 3;$j++){$gap+=[Math]::Pow($e.items[$cue].tip[$j]-$a.nativeGripTracking[1][$j],2)};$gap=[Math]::Sqrt($gap)
 $palmAxial=0.;for($j=0;$j -lt 3;$j++){$palmAxial+=($e.items[$cue].tip[$j]-$e.palms[1][$j])*$e.items[$cue].axis[$j]}
 $report.tipToRenderedPalmAxialMeters=$palmAxial
 Assert-Equal ($palmAxial -gt 1.0 -and $palmAxial -lt 1.32) $true 'Native rear palm holds nearer Sunny authored grip, not extreme butt'|Out-Host
 $report.tipToRightGrip=$gap;Assert-Equal ($gap -gt .75 -and $gap -lt 1.45) $true 'Native transfer retains a usable rear-shaft grip'|Out-Host
 Move-TransferHand l @(-.25,.45,-.2) @(0,20,0) 650
 Save-Eyes 'pool-cue-transferred-right'|Out-Host;$report.pass=$true
} catch {$report.error=$_.Exception.Message;throw} finally {
 $report|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\pool-equipment\cue-hand-transfer.json"
}
