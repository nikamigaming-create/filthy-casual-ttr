param([switch]$Bat)
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -5 0','btn a press 180')
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 180';Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 12','player.SetPos X -72500','player.SetPos Y 2000','player.SetAngle Z 0')|Out-Null
$car=Get-Native 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00D802") 1 300 0'
$carRef='(StringToRef "'+('{0:X8}' -f [int]$car)+'")'
Get-Native ('player.AuxiliaryVariableSetRef "*FCGlassProbe" '+$carRef)|Out-Null
Start-Sleep -Seconds 4
function Glass {Get-Content "$script:Session\vehicle-glass.json" -Raw|ConvertFrom-Json}
Assert-Equal (Glass).panes.Count 8 'Eight native sedan window panes'
$pane=@((Glass).panes|Where-Object name -eq 'FCGlassPane02')[0]
$q=$pane.tracking;$n=$pane.normal
$length=[Math]::Sqrt($n[0]*$n[0]+$n[2]*$n[2]);$nx=$n[0]/$length;$nz=$n[2]/$length
$yaw=[Math]::Atan2($nx,$nz)*180/[Math]::PI
$standOff=if($Bat){1.05}else{.65};$eyeAbove=if($Bat){.65}else{.25}
$head=@(($q[0]+$nx*$standOff),($q[1]+$eyeAbove),($q[2]+$nz*$standOff))
Send-XR ("head to {0:F5} {1:F5} {2:F5} {3:F3} -12 0 1800" -f $head[0],$head[1],$head[2],$yaw)
Send-XR ("hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} 50 0 1800" -f ($head[0]-.2*$nz),($head[1]-.45),($head[2]+.2*$nx),$yaw)
function Reach([double]$distance,[int]$ms){Send-XR ("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} 55 0 {4}" -f ($q[0]+$nx*$distance),$q[1],($q[2]+$nz*$distance),$yaw,$ms)}
Reach .4 1800;Start-Sleep -Seconds 2
$batOffset=@(0,0,0)
if($Bat){
 $weapon=Get-Native 'WeapBaseballBat'
 Send-Game @(("player.AddItem {0:X8} 1" -f [int]$weapon),'sc_weapons')|Out-Null
 Start-Sleep -Milliseconds 300
 Send-Game ("sc_pick {0:X8}" -f [int]$weapon)|Out-Null
 Start-Sleep -Seconds 2
 Send-XR 'grip r .9';Start-Sleep -Milliseconds 700
 Assert-Equal (Glass).meleeValid 1 'Visible baseball bat supplies its real striking tip'
 # Measure the native mesh in the strike orientation, not the upright carry
 # orientation. The take below rotates the wrist through a real bat swing.
 # Orient away from the vehicle so the preparation itself cannot hit it.
 Send-XR ("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} 55 0 2000" -f ($q[0]+$nx*1.6),($q[1]+.05),($q[2]+$nz*1.6),$yaw)
 Start-Sleep -Milliseconds 2400
 Send-XR ("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} -35 0 2500" -f ($q[0]+$nx*1.6),($q[1]+.05),($q[2]+$nz*1.6),$yaw)
 Start-Sleep -Milliseconds 2900
 $tip=(Glass).meleeTip
 $state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 for($i=0;$i -lt 3;$i++){$batOffset[$i]=$state.handR.pos[$i]-$tip[$i]}
 function Reach([double]$distance,[int]$ms){Send-XR ("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} -35 0 {4}" -f ($q[0]+$nx*$distance+$batOffset[0]),($q[1]+$batOffset[1]),($q[2]+$nz*$distance+$batOffset[2]),$yaw,$ms)}
 Reach .35 2800;Start-Sleep -Milliseconds 3200
 # Fit the approach to the final native attachment, including TTR's pose
 # settling, before recording. No game transforms or impact flags are forced.
 for($fit=0;$fit -lt 3;$fit++){
  $q=@((Glass).panes|Where-Object name -eq 'FCGlassPane02')[0].tracking
  $tip=(Glass).meleeTip;$desired=@(($q[0]+$nx*.35),$q[1],($q[2]+$nz*.35))
  $error=0
  for($i=0;$i -lt 3;$i++){$delta=$desired[$i]-$tip[$i];$error+=$delta*$delta;$batOffset[$i]+=$delta}
  if([Math]::Sqrt($error) -lt .025){break}
  Reach .35 1500;Start-Sleep -Milliseconds 1900
 }
}
Assert-Equal (Glass).broken 0 'Window intact before the contact test'
$out=Join-Path $script:Repo $(if($Bat){'outputs\window-bat-current'}else{'outputs\window-bash-current'});New-Item -ItemType Directory -Force $out|Out-Null
$record=$null
try{
 Send-XR 'video on'
 $gameId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
 $ready=Join-Path $out 'stereo.ready.json';if(Test-Path -LiteralPath $ready){Remove-Item -LiteralPath $ready}
 $record=Start-Process py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$gameId,'--seconds',24,'--audio','--out',"`"$out\stereo.mp4`"") -WindowStyle Hidden -PassThru
 $deadline=[DateTime]::UtcNow.AddSeconds(12)
 while(!(Test-Path -LiteralPath $ready)){if($record.HasExited -or [DateTime]::UtcNow -gt $deadline){throw 'Recording unavailable'};Start-Sleep -Milliseconds 100}
 Start-Sleep -Seconds 1
 Send-XR 'grip r .9'
 Reach -.025 2500;Start-Sleep -Seconds 3
 Assert-Equal (Glass).broken 0 'Gentle contact does not shatter glass'
 Reach .4 1200;Start-Sleep -Seconds 2
 if($Bat){
  Send-XR ("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} 45 -10 950" -f ($q[0]+$nx*.25+$batOffset[0]+$nz*.15),($q[1]+$batOffset[1]+.2),($q[2]+$nz*.25+$batOffset[2]-$nx*.15),($yaw+15))
  Start-Sleep -Milliseconds 1200
 }
 Save-Eyes 'vehicle-bash-before'|Out-Null
 Reach $(if($Bat){-.45}else{-.12}) $(if($Bat){320}else{180});Start-Sleep -Milliseconds 500
 Reach .25 900;Start-Sleep -Seconds 2
 if(!$Bat){Send-XR 'grip r 0'}
 Save-Eyes 'vehicle-bash-after'|Out-Null
 $result=Glass;$result|ConvertTo-Json -Depth 5|Set-Content "$out\result.json"
 if($Bat){
  Send-XR ("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} -85 0 1600" -f ($head[0]+$nz*.4-$nx*.12),($head[1]-.55),($head[2]-$nx*.4-$nz*.12),$yaw)
  Start-Sleep -Milliseconds 1900
 }
 Send-XR ("head to {0:F5} {1:F5} {2:F5} {3:F3} -40 0 1400" -f $head[0],$head[1],$head[2],$yaw)
 Start-Sleep -Milliseconds 1800
 Save-Eyes 'vehicle-bash-debris'|Out-Null
 if(!$record.WaitForExit(22000)){throw 'Window recording timeout'}
 if($record.ExitCode -ne 0){throw 'Window recording failed'}
 Assert-Equal ($result.broken -gt 0) $true 'Tracked strike shatters its contacted window'
 Assert-Equal ($result.scatterLanded -gt 0) $true 'Glass scatter lands on real surfaces'
 Assert-Equal ($result.soundRequests -gt 0) $true 'Native glass smash sound dispatched'
}finally{if($record -and !$record.HasExited){Stop-Process -Id $record.Id};Send-XR @('video off','input clear')}
