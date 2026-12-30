# QA only. Stage the player on clear floor; use normal controller grip at the
# owned cue's rear shaft. Never changes equipment transforms or forces a grab.
. "$PSScriptRoot\pool-equipment-helpers.ps1"
$directPid=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$directDeadline=[DateTime]::UtcNow.AddSeconds(65)
$rearLocal=@(-79.8799566,0.,4.3649885)
$script:DirectPickupPriorGrip=$null
$script:DirectPickupStalls=0
$directReport=[ordered]@{pid=$directPid;pass=$false;started=[DateTime]::UtcNow.ToString('o');samples=@();error=$null}
function Read-DirectCueTarget {
 if([DateTime]::UtcNow -gt $directDeadline){throw 'Direct rear-grip stage exceeded 65 seconds'}
 $a=Get-Addon
 if($a.nativeTopMenu -eq 1009 -or !$a.gestureGameplayAllowed){throw 'Native gameplay controls are blocked by a menu; do not diagnose this as a failed pickup'}
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 if($s.pid -ne $directPid -or !$s.sessionRunning){throw 'Simulator session changed'}
 if(!$s.handR.valid -or $a.nativeGripTracking.Count -ne 2){throw 'Current native controller grip unavailable'}
 $raw=& python "$PSScriptRoot\pool-equipment-pose.py" point --item 0 --local-point $rearLocal[0] $rearLocal[1] $rearLocal[2]
 if($LASTEXITCODE -ne 0){throw 'Cannot transform the current cue rear point'}
 $aim=$raw|ConvertFrom-Json
 $world=$aim.point_world
 if($world[0] -lt 288 -or $world[0] -gt 423 -or $world[1] -lt -534 -or $world[1] -gt -442 -or $world[2] -lt 3522 -or $world[2] -gt 3529){throw 'Cue rear left its support; stop instead of chasing a displaced or falling prop'}
 return @{aim=$aim;addon=$a;state=$s}
}
function Move-DirectGrip([double[]]$Target,[double[]]$Angles=@(0,0,0)) {
 $a=Get-Addon;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 if($s.pid -ne $directPid -or !$s.handR.valid -or $a.nativeGripTracking.Count -ne 2){throw 'Native grip tracking lost'}
 $d=@(0.,0.,0.);$length=0.
 for($j=0;$j -lt 3;$j++){$d[$j]=$Target[$j]-$a.nativeGripTracking[1][$j];$length+=$d[$j]*$d[$j]}
 $length=[Math]::Sqrt($length)
 $directReport.samples+=,@{time=[DateTime]::UtcNow.ToString('o');target=$Target;nativeGrip=$a.nativeGripTracking[1];controller=$s.handR.pos;error=$length}
 if($length -lt .018){$script:DirectPickupStalls=0;$script:DirectPickupPriorGrip=$null;return $length}
 # A blocked native hand must not be driven farther through its collider.
 if($null -ne $script:DirectPickupPriorGrip){
  $nativeTravel=0.;for($j=0;$j -lt 3;$j++){$nativeTravel+=[Math]::Pow($a.nativeGripTracking[1][$j]-$script:DirectPickupPriorGrip[$j],2)}
  if([Math]::Sqrt($nativeTravel) -lt .006 -and $length -gt .024){$script:DirectPickupStalls++}else{$script:DirectPickupStalls=0}
  if($script:DirectPickupStalls -ge 2){throw 'Native grip is collision-blocked; stop before pushing the cue off its support'}
 }
 $script:DirectPickupPriorGrip=@($a.nativeGripTracking[1])
 $gain=[Math]::Min(.8,.12/[Math]::Max(.0001,$length));$p=@(0.,0.,0.);$reach=0.
 for($j=0;$j -lt 3;$j++){$p[$j]=$s.handR.pos[$j]+$gain*$d[$j];$reach+=[Math]::Pow($p[$j]-$s.head.pos[$j],2)}
 if([Math]::Sqrt($reach) -gt .90 -or [Math]::Abs($p[0]) -gt .65 -or $p[2] -lt -1.0 -or $p[2] -gt .25){throw 'Rear pickup would exceed comfortable tracked controller reach; restage the body'}
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 450" -f $p[0],$p[1],$p[2],$Angles[0],$Angles[1],$Angles[2]))
 Start-Sleep -Milliseconds 570
 return $length
}
try {
 $e=Get-PoolEquipment
 if(@($e.items|Where-Object {($_.held -band 2) -ne 0}).Count){throw 'Direct rear-grip stage requires an empty right hand'}
 Send-XR @('grip r 0','trigger r 0','hand r to grip .18 .40 -.30 0 0 0 650','hand l to grip -.20 .30 -.15 0 40 -60 650')
 Start-Sleep -Milliseconds 800
 Send-Game @('CloseAllMenus')|Out-Null
 Start-Sleep -Milliseconds 600
 Assert-Equal (Get-Native 'MenuMode') 0 'Native gameplay accepts the cue pickup controls'|Out-Host
 $fit=Read-DirectCueTarget;$world=$fit.aim.point_world
 if($world[0] -lt 288 -or $world[0] -gt 423 -or $world[1] -lt -534 -or $world[1] -gt -442 -or $world[2] -lt 3522 -or $world[2] -gt 3529){throw 'Cue0 rear is no longer on the known support table; preserve it and restage manually'}
 # South of Table02, outside its measured footprint and away from Sunny's path.
 # Let native room-scale locomotion settle before choosing the world stance.
 Send-XR @('head to 0 .75 -.25 0 -30 0 800')
 Start-Sleep -Milliseconds 1000
 Send-Game @(("player.SetPos X {0:F4}" -f ($world[0]-8)),("player.SetPos Y {0:F4}" -f ($world[1]-55)),'player.SetPos Z 3457')|Out-Null
 Start-Sleep -Milliseconds 650
 for($turn=0;$turn -lt 10;$turn++){
  $fit=Read-DirectCueTarget;$t=$fit.aim.target_tracking;$a=$fit.addon
  $bearing=[Math]::Atan2(-($t[0]-$a.nativeHeadTracking[0]),-($t[2]-$a.nativeHeadTracking[2]))*180/[Math]::PI
  if([Math]::Abs($bearing) -lt 20){break}
  $direction=-[Math]::Sign($bearing)
  Send-XR @("stick r $direction 0");Start-Sleep -Milliseconds 180
  Send-XR @('stick r center');Start-Sleep -Milliseconds 500
 }
 if([Math]::Abs($bearing) -ge 20){throw 'Could not face the rear pickup point with native turning'}
 Pool-Look $t 700|Out-Null
 # Face the grip down toward the shaft (-65 pitch), then approach from above.
 # Approach with an open hand, then lower over cue0. This avoids
 # dragging through the three neighboring real cues before closing the grip.
 foreach($height in @(.16,.045)){
  if($height -lt .1){Send-XR @('grip r 1');Start-Sleep -Milliseconds 60}
  for($i=0;$i -lt 9;$i++){
   if(((Get-PoolEquipment).items[0].held -band 2) -ne 0){$residual=0.;break}
   $fit=Read-DirectCueTarget;$t=$fit.aim.target_tracking
   $target=@($t[0],($t[1]+$height),$t[2]);$residual=Move-DirectGrip $target
   if($residual -lt .018){break}
  }
  if($residual -ge .04){throw "Native grip did not reach the cue rear point: $residual m"}
 }
 Save-Eyes 'pool-cue-rear-before-grip'|Out-Host
 Send-XR @('grip r 1');Start-Sleep -Milliseconds 650
 $e=Get-PoolEquipment
 Assert-Equal ($e.items[0].held -band 2) 2 'Normal direct grip picks up cue0 by its rear shaft'|Out-Host
 $directReport.reference=$e.items[0].ref
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$p=$s.handR.pos;$angles=$s.handR.ypr
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 800" -f $p[0],($p[1]+.12),($p[2]+.04),$angles[0],$angles[1],$angles[2]))
 Start-Sleep -Milliseconds 1000
 $e=Get-PoolEquipment;$a=Get-Addon
 Assert-Equal ($e.items[0].held -band 2) 2 'The same cue remains natively held after lifting clear'|Out-Host
 $tipGap=0.;for($j=0;$j -lt 3;$j++){$tipGap+=[Math]::Pow($e.items[0].tip[$j]-$a.nativeGripTracking[1][$j],2)}
 $tipGap=[Math]::Sqrt($tipGap);$directReport.tipToGripMetres=$tipGap
 Assert-Equal ($tipGap -gt .75 -and $tipGap -lt 1.45) $true 'Visible cue has a rear grip, not a tip grip'|Out-Host
 Save-Eyes 'pool-cue-rear-held'|Out-Host
 $directReport.pass=$true
} catch {$directReport.error=$_.Exception.Message;throw}
finally {
 $directReport.finished=[DateTime]::UtcNow.ToString('o')
 $directReport|ConvertTo-Json -Depth 12|Set-Content -LiteralPath "$script:Repo\work\pool-equipment\direct-rear-grip.json"
 # A successful stage intentionally leaves cue0 held for the same-match shot.
}
