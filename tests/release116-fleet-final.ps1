. "$PSScriptRoot\runtime-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Native_Verified'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Park-Hands
$manifest=Get-Content "$script:Repo\work\base-native-verified.json" -Raw|ConvertFrom-Json
if($env:FC_FLEET_IDS){$manifest.vehicles=@($manifest.vehicles|Where-Object {$_.id -in ($env:FC_FLEET_IDS -split ',')})}
$results=[Collections.Generic.List[object]]::new()
function Value($hex,$code){Get-Native ('Call (CompileScript "FCSettlementValue.txt") (StringToRef "'+$hex+'") '+$code)}
function Snapshot {Get-Content "$script:Session\vehicle-state.json" -Raw|ConvertFrom-Json}
function Aim($hex,$zOffset=110){
 # Several source meshes include huge nonvisual bounds. Aim at the actual
 # reference position through the measured native tracking frame instead.
 Park-Hands;$a=Get-Addon;$l=$a.nativeGripPoints[0];$r=$a.nativeGripPoints[1];$tl=$a.nativeGripTracking[0];$tr=$a.nativeGripTracking[1]
 $dx=$r[0]-$l[0];$dy=$r[1]-$l[1];$len=[Math]::Sqrt($dx*$dx+$dy*$dy);$rx=$dx/$len;$ry=$dy/$len;$u=$len/($tr[0]-$tl[0]);$fx=-$ry;$fy=$rx
 $wx=(Value $hex 0)-$l[0];$wy=(Value $hex 1)-$l[1];$wz=(Value $hex 2)+$zOffset-$l[2]
 $x=$tl[0]+($wx*$rx+$wy*$ry)/$u;$y=$tl[1]+$wz/$u-(1.15+$a.heightOffset);$z=$tl[2]-($wx*$fx+$wy*$fy)/$u+.25
 $yaw=[Math]::Atan2(-$x,-$z)*180/[Math]::PI;$pitch=[Math]::Atan2($y,[Math]::Sqrt($x*$x+$z*$z))*180/[Math]::PI
 Write-Output (@{aimRef=$hex;height=$zOffset;vector=@($x,$y,$z);yaw=$yaw;pitch=$pitch;units=$u}|ConvertTo-Json -Compress)
 Send-XR @('hand r aimtrim -40 0',"head to 0 1.1 0 $yaw 0 0 500","hand r grip pose 0 1.15 -.25 $yaw $($pitch+40) 0")
 $script:boardYaw=$yaw
 Start-Sleep -Milliseconds 450
}
foreach($v in $manifest.vehicles){
 $r=[ordered]@{name=$v.name;id=$v.id;ref=$v.ref;entered=$false;motion=$false;steering=$false;stopped=$false;exited=$false;error=$null}
 Write-Output "CHECK $($v.name) $($v.id)"
 try{
  # Keep independent cases independent: a previous exit/relocation must not
  # leave an injured/dead player or a carried native seat state in the next car.
  Send-Game 'load FC_Base_Native_Verified'|Out-Null;Start-Sleep -Seconds 5
  for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 300}
  Assert-Equal (Get-Native 'player.GetDead') 0 'Fleet case starts alive'
  Send-XR @('input clear','head pose 0 1.1 0 0 0 0');Park-Hands
  $ground=Get-Native 'GetTerrainHeight -54000 -81000'
  Get-Native ('Call (CompileScript "FCReadyPlace.txt") (StringToRef "'+$v.ref+'") (-54000) (-81000) ('+($ground+20)+') (180)')|Out-Null
  Send-Game @('player.SetPos X -54200','player.SetPos Y -81000',"player.SetPos Z $($ground+10)",'player.SetAngle Z 90','player.SetWeaponOut 0')|Out-Null
  Start-Sleep -Seconds 2
  foreach($aimHeight in 110,60,180){
   Aim $v.ref $aimHeight;Send-XR 'btn a press 180';Start-Sleep -Seconds 2
   $probe=Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json
   if($probe.driving -eq 3 -and $probe.target -eq [Convert]::ToInt64($v.ref,16)){break}
   $a=Get-Addon;Write-Output (@{aim=$aimHeight;hud=$a.worldHud;menu=$a.menu;probe=$probe}|ConvertTo-Json -Depth 5 -Compress)
  }
  if($probe.driving -ne 3 -or $probe.target -ne [Convert]::ToInt64($v.ref,16)){throw 'Point-and-A did not enter this car'}
  $r.entered=$true
  Park-Hands;Send-XR "head to 0 1.1 0 $script:boardYaw -12 0 800";Start-Sleep -Seconds 1
  $s=Snapshot;if($s.car -ne $probe.target -or !$s.active){throw 'Vehicle bridge not active on this model'}
  Save-Eyes ('fleet-'+$v.id+'-pilot')|Out-Null
  $script:events=[Collections.Generic.List[object]]::new();Start-Take (($(if($env:FC_TAKE_TAG){$env:FC_TAKE_TAG}else{'release116-fleet'}))+'-'+$v.id) 30;Mark ($v.name+' pilot view');Start-Sleep -Seconds 2
  $start=$s.position;Send-XR 'stick l 0 .5';Start-Sleep -Milliseconds 1400
  $s=Snapshot;$distance=[math]::Sqrt([math]::Pow($s.position[0]-$start[0],2)+[math]::Pow($s.position[1]-$start[1],2));$r.travel=$distance;$r.motion=$distance -gt 30
  Send-XR 'stick l .45 .5';Start-Sleep -Milliseconds 800
  $s=Snapshot;$r.steering=[math]::Abs($s.steer) -gt .2
  Send-XR 'stick l 0 -1';Start-Sleep -Milliseconds 350;Send-XR 'stick l 0 0';Start-Sleep -Milliseconds 1300
  $a=Snapshot;Start-Sleep -Milliseconds 500;$b=Snapshot;$residual=[math]::Sqrt([math]::Pow($a.position[0]-$b.position[0],2)+[math]::Pow($a.position[1]-$b.position[1],2));$r.stopTravel=$residual;$r.stopped=$residual -lt 8
  $r.stopState=Get-Content "$script:Session\arcade-drive.json" -Raw|ConvertFrom-Json
  if($env:FC_STOP_PROBE -eq '1'){
   $r.velocityX=Get-Native ('Call (CompileScript "FCVehicleVelocity.txt") (StringToRef "'+$v.ref+'") 0')
   $r.velocityY=Get-Native ('Call (CompileScript "FCVehicleVelocity.txt") (StringToRef "'+$v.ref+'") 1')
   Get-Native ('Call (CompileScript "FCVehicleVelocity.txt") (StringToRef "'+$v.ref+'") 2')|Out-Null
   $a=Snapshot;Start-Sleep -Seconds 1;$b=Snapshot
   $r.afterVelocityClear=[math]::Sqrt([math]::Pow($a.position[0]-$b.position[0],2)+[math]::Pow($a.position[1]-$b.position[1],2))
  }
  Mark 'Stopped';Finish-Take;Stop-Take
  Send-XR 'btn b press 180';Start-Sleep -Seconds 1
  $r.exited=(Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving -eq 0
  $r.alive=(Get-Native 'player.GetDead') -eq 0
  if(!$r.exited){throw 'B did not exit'}
  Get-Native ('Call (CompileScript "FCReadyPlace.txt") (StringToRef "'+$v.ref+'") ('+$v.x+') ('+$v.y+') ('+$v.z+') (0)')|Out-Null
 }catch{
  Stop-Take
  $r.error=$_.Exception.Message
  Save-Eyes ('fleet-'+$v.id+'-failed')|Out-Null
  Send-XR 'input clear';Send-Game 'load FC_Base_Native_Verified'|Out-Null;Start-Sleep -Seconds 6
  for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 300}
 }
 $results.Add($r);$results|ConvertTo-Json -Depth 6|Set-Content "$script:Repo\work\fleet-116-final-targeted.json"
 Write-Output ($r|ConvertTo-Json -Compress)
}
