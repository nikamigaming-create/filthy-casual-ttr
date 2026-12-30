. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR Latest - Compatibility Test\NVSE\Plugins\TTWVR.dll'
$script:Guide=Join-Path $script:Repo 'outputs\pool-equipment'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\TTWVR Latest - Compatibility Test\NVSE\Plugins\FilthyCasualPool.dll'
# QA choreography only: change the player's stance and tracked controller poses.
# No ball/cue transforms, ownership, collision or hit state are written.
$script:ShotForward=@(0.,0.,-1.)
$script:ShotPid=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$script:ShotReport=[ordered]@{pid=$script:ShotPid;started=[DateTime]::UtcNow.ToString('o');pass=$false;stance=$null;targets=@();address=@();error=$null}
function Assert-ShotTarget([double[]]$Position,[string]$Label,$State){
 if($Position.Count -ne 3 -or !$State.head.valid){throw "$Label has no valid raw XR head/target"}
 $reach=0.;$forward=0.;$headForward=0.;$lateral=0.
 for($j=0;$j -lt 3;$j++){
  if([double]::IsNaN($Position[$j]) -or [double]::IsInfinity($Position[$j])){throw "$Label is nonfinite"}
  $reach+=[Math]::Pow($Position[$j]-$State.head.pos[$j],2)
  $forward+=$Position[$j]*$script:ShotForward[$j]
  $headForward+=($Position[$j]-$State.head.pos[$j])*$script:ShotForward[$j]
 }
 $reach=[Math]::Sqrt($reach)
 $lateral=$Position[0]*(-$script:ShotForward[2])+$Position[2]*$script:ShotForward[0]
 # Raw tracking origin is the staged body; head lean is already in State.head.
 # Do not add the saved seated-height offset to either side of this comparison.
 if($reach -gt .90 -or $forward -lt -.05 -or $headForward -gt .90 -or [Math]::Abs($lateral) -gt .65){throw "$Label exceeds natural stance: head distance=$reach, body forward=$forward, lateral=$lateral; restage body"}
 return @{headDistance=$reach;headRelativeForward=$headForward;bodyForward=$forward;bodyLateral=$lateral}
}
function Send-ShotHand([double[]]$Position,[double[]]$Angles,[int]$Duration,[string]$Label){
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 if($s.pid -ne $script:ShotPid -or !$s.sessionRunning -or !$s.handR.valid){throw 'Shot session/controller changed'}
 $bounds=Assert-ShotTarget $Position $Label $s
 $script:ShotReport.targets+=,@{label=$Label;position=$Position;angles=$Angles;rawHead=$s.head.pos;bounds=$bounds;time=[DateTime]::UtcNow.ToString('o')}
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} {6}" -f $Position[0],$Position[1],$Position[2],$Angles[0],$Angles[1],$Angles[2],$Duration))
}
function Read-ShotCue {
 $e=Get-PoolEquipment
 $held=@($e.items[0..3]|Where-Object {$_.valid -and ($_.held -band 2) -ne 0})
 if($held.Count -ne 1 -or !$held[0].publication -or $held[0].poseQpc -le 0){throw 'One current visibly published native right-hand cue is required'}
 if((Get-Item "$script:Session\pool-equipment.json").LastWriteTimeUtc -lt [DateTime]::UtcNow.AddSeconds(-1)){throw 'Native equipment publication is stale'}
 return $held[0]
}
try {
$initialCue=Read-ShotCue;$script:ShotReport.reference=$initialCue.ref
$script:ShotReport.initialShots=(Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json).shots
$e=Get-PoolEquipment;$bw=$e.items[8].world;$gripState=Get-Addon
$nativeGrip=$gripState.nativeGripTracking[1]
if($nativeGrip.Count -ne 3){throw 'Current native right grip is required for shot stance'}
$axisLength=0.;$axial=0.;$gripDistance2=0.
for($j=0;$j -lt 3;$j++){$axisLength+=[Math]::Pow($initialCue.axis[$j],2)}
$axisLength=[Math]::Sqrt($axisLength)
if($axisLength -lt .99 -or $axisLength -gt 1.01){throw 'Visible cue axis is invalid for stance'}
for($j=0;$j -lt 3;$j++){
 $delta=$initialCue.tip[$j]-$nativeGrip[$j]
 $axial+=$delta*$initialCue.axis[$j]/$axisLength;$gripDistance2+=$delta*$delta
}
if([double]::IsNaN($axial) -or [double]::IsInfinity($axial) -or $axial -lt .5 -or $axial -gt 1.6){throw "Native rear grip axial distance is invalid: $axial"}
# Measure the actual native grip: shared rear pickup need not land at80gu.
# Reserve12cm address,15cm backswing and20cm forward-of-body margin.
$stanceDistance=[Math]::Max(119.,70.*($axial+.12+.15+.20))
# Approach the closest rail; a ball deep along the length must use a side
# rail so the authored bridge is reachable. Keep a clear floor boundary.
$rails=@(
 @{name='west';distance=[Math]::Abs($bw[0]-146)},
 @{name='east';distance=[Math]::Abs(270-$bw[0])},
 @{name='north';distance=[Math]::Abs(-53-$bw[1])},
 @{name='south';distance=[Math]::Abs($bw[1]+283)}
)
# Flat-cloth Sunny bridge needs room for its palm and forward fingers.
$eligibleRails=@($rails|Where-Object {$_.distance -ge 32.}|Sort-Object distance)
if(!$eligibleRails.Count){throw 'No rail has the32gu runway required by the cloth bridge'}
$rail=$eligibleRails[0].name
$railDecision=@{selected=$rail;minimumClothRunwayGameUnits=32.;candidates=$rails;rejected=@($rails|Where-Object {$_.distance -lt 32.});reason='Nearest rail with source bridge and finger-envelope runway'}
$stanceX=[double]$bw[0];$y=[double]$bw[1]
switch($rail){
 'west' {$stanceX=[Math]::Min($bw[0]-$stanceDistance,121.)}
 'east' {$stanceX=[Math]::Max($bw[0]+$stanceDistance,295.)}
 'north' {$y=[Math]::Max($bw[1]+$stanceDistance,-15.)}
 'south' {$y=[Math]::Min($bw[1]-$stanceDistance,-321.)}
}
$actualStanceDistance=[Math]::Sqrt([Math]::Pow($stanceX-$bw[0],2)+[Math]::Pow($y-$bw[1],2))
$script:ShotReport.stance=@{railDecision=$railDecision;rail=$rail;ballWorld=$bw;playerWorld=@($stanceX,$y,3457);behindBallGameUnits=$actualStanceDistance;requestedBehindBallGameUnits=$stanceDistance;measuredGripAxialMeters=$axial;measuredGripLateralMeters=[Math]::Sqrt([Math]::Max(0.,$gripDistance2-$axial*$axial));addressMeters=.12;backswingMeters=.15;forwardMarginMeters=.20}
Write-Output ("Measured rear grip {0:F3}m; {1} rail stance {2:F2} game units behind ball" -f $axial,$rail,$actualStanceDistance)

# Settle tracked head translation before world placement: roomscale motion
# otherwise moves the player again after SetPos and invalidates the stance.
Send-XR @('head to 0 .35 -1.10 0 -25 0 900')
Start-Sleep -Milliseconds 1100
Send-Game @(("player.SetPos X {0:F4}" -f $stanceX),("player.SetPos Y {0:F4}" -f $y),'player.SetPos Z 3457')|Out-Null
Start-Sleep -Milliseconds 350
Send-XR @('hand l to grip -.20 .35 -.30 0 40 -75 900')
Send-ShotHand @(.20,.4,-.55) @(0,30,0) 900 'initial neutral right hand'
Start-Sleep -Milliseconds 1100
Face-PoolItem 8
# Player reference and raw tracking origin differ with roomscale head lean.
# Correct only the player stance from observed head-to-ball separation; never
# move equipment or relax hand reach. Two bounded passes retain floor clamps.
$script:ShotReport.stance.corrections=@()
for($stagePass=0;$stagePass -lt 2;$stagePass++){
 $a=Get-Addon;$e=Get-PoolEquipment;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $ballNow=$e.items[8].tracking;$dx=$ballNow[0]-$a.nativeHeadTracking[0];$dz=$ballNow[2]-$a.nativeHeadTracking[2]
 $headSeparation=[Math]::Sqrt($dx*$dx+$dz*$dz)
 if($headSeparation -lt .1){throw 'Invalid observed head-to-ball stance'}
 $lean=($s.head.pos[0]*$dx+$s.head.pos[2]*$dz)/$headSeparation
 $desiredHeadSeparation=$stanceDistance/70.-$lean
 $excess=$headSeparation-$desiredHeadSeparation
 if([double]::IsNaN($excess) -or [double]::IsInfinity($excess)){throw 'Nonfinite observed stance correction'}
 if([Math]::Abs($excess) -lt .035){break}
 $px=Get-Native 'player.GetPos X';$py=Get-Native 'player.GetPos Y'
 $ballWorldNow=$e.items[8].world;$wx=$ballWorldNow[0]-$px;$wy=$ballWorldNow[1]-$py;$wn=[Math]::Sqrt($wx*$wx+$wy*$wy)
 if($wn -lt 1){throw 'Invalid world direction for stance correction'}
 $step=[Math]::Max(-.5,[Math]::Min(.5,$excess))*70.
 $nextX=$px+$wx/$wn*$step;$nextY=$py+$wy/$wn*$step
 # SetPos is the projected head reference. Enforce floor clearance on the
 # tracking/body origin, subtracting the actual horizontal head displacement.
 $headFrame=(& python "$PSScriptRoot\pool-bot-sunny-motion.py" --head-offset)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0 -or $headFrame.pid -ne $script:ShotPid){throw 'Native body/head frame fit failed'}
 $hx=$headFrame.worldHeadHorizontalGameUnits[0];$hy=$headFrame.worldHeadHorizontalGameUnits[1]
 $bodyX=$px-$hx;$bodyY=$py-$hy;$nextBodyX=$nextX-$hx;$nextBodyY=$nextY-$hy
 switch($rail){
  'west' {$nextBodyX=[Math]::Min($nextBodyX,121.)}
  'east' {$nextBodyX=[Math]::Max($nextBodyX,295.)}
  'north' {$nextBodyY=[Math]::Max($nextBodyY,-15.)}
  'south' {$nextBodyY=[Math]::Min($nextBodyY,-321.)}
 }
 $nextX=$nextBodyX+$hx;$nextY=$nextBodyY+$hy
 $script:ShotReport.stance.corrections+=,@{pass=$stagePass;headSeparation=$headSeparation;desiredHeadSeparation=$desiredHeadSeparation;rawHeadForwardLean=$lean;excessMeters=$excess;actualPlayerReferenceWorld=@($px,$py);actualBodyOriginWorld=@($bodyX,$bodyY);targetPlayerReferenceWorld=@($nextX,$nextY);targetBodyOriginWorld=@($nextBodyX,$nextBodyY);headHorizontalWorld=@($hx,$hy);worldTrackingFitErrorMeters=$headFrame.worldTrackingFitErrorMeters;boundedStepGameUnits=$step}

 Write-Output ("Stance correction {0}: head separation {1:F3}m -> {2:F3}m" -f $stagePass,$headSeparation,$desiredHeadSeparation)
 Send-Game @(("player.SetPos X {0:F4}" -f $nextX),("player.SetPos Y {0:F4}" -f $nextY))|Out-Null
 Start-Sleep -Milliseconds 600
 Face-PoolItem 8
}
$settledHeadFrame=(& python "$PSScriptRoot\pool-bot-sunny-motion.py" --head-offset)|ConvertFrom-Json
if($LASTEXITCODE -ne 0 -or $settledHeadFrame.pid -ne $script:ShotPid){throw 'Settled body frame fit failed'}
$settledX=Get-Native 'player.GetPos X';$settledY=Get-Native 'player.GetPos Y'
$script:ShotReport.stance.settledPlayerReferenceWorld=@($settledX,$settledY)
$script:ShotReport.stance.settledBodyOriginWorld=@(($settledX-$settledHeadFrame.worldHeadHorizontalGameUnits[0]),($settledY-$settledHeadFrame.worldHeadHorizontalGameUnits[1]))
$e=Get-PoolEquipment;$a=Get-Addon;$ball=$e.items[8].tracking;$dx=$ball[0]-$a.nativeHeadTracking[0];$dz=$ball[2]-$a.nativeHeadTracking[2];$n=[Math]::Sqrt($dx*$dx+$dz*$dz);if($n -lt .1){throw 'Ball direction is too short'};$axis=@(($dx/$n*.9928),-.12,($dz/$n*.9928));$script:ShotForward=@(($dx/$n),0.,($dz/$n));Pool-Look $ball 700
for($i=0;$i -lt 7;$i++){
 $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" align --hand R --axis $axis[0] $axis[1] $axis[2] --max-angle 35)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Align failed'};if($fit.axis_error_degrees -lt 1){break}
 $p=$fit.keep_position;$r=$fit.target_ypr
 Send-ShotHand $p $r 450 'align cue';Start-Sleep -Milliseconds 570
}
Assert-Equal ($fit.axis_error_degrees -lt 3) $true 'Native cue axis aligns before address'|Out-Host
$target=@(($ball[0]-.12*$axis[0]),($ball[1]-.12*$axis[1]),($ball[2]-.12*$axis[2]))
# Reserve room for the rear hand from its ACTUAL aligned native attachment.
# If the predicted address is behind the head and beyond80cm, move the
# player outward, at most15cm total. Never move a cue or widen arm limits.
$outwardUsed=0.;$script:ShotReport.stance.rearReachCorrections=@()
for($reachPass=0;$reachPass -lt 2;$reachPass++){
 $predCue=Read-ShotCue;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $predTarget=@(0.,0.,0.)
 for($j=0;$j -lt 3;$j++){$predTarget[$j]=$s.handR.pos[$j]+$target[$j]-$predCue.tip[$j]}
 $pred=@{target_pos=$predTarget}
 $distance2=0.;$along=0.
 for($j=0;$j -lt 3;$j++){$d=$pred.target_pos[$j]-$s.head.pos[$j];$distance2+=$d*$d;$along+=$d*$script:ShotForward[$j]}
 if($distance2 -le .8*.8){break}
 if($along -ge 0){throw 'Predicted rear address is forward beyond reach; outward stance cannot correct it'}
 $disc=$along*$along-($distance2-.8*.8)
 if($disc -lt 0){throw 'Predicted rear address lateral/vertical displacement cannot fit80cm reach'}
 $needed=-$along-[Math]::Sqrt($disc)
 $shift=[Math]::Min(.15-$outwardUsed,[Math]::Max(.025,$needed+.015))
 if($shift -le .001){break}
 $px=Get-Native 'player.GetPos X';$py=Get-Native 'player.GetPos Y';$e=Get-PoolEquipment;$bwNow=$e.items[8].world
 $awayX=$px-$bwNow[0];$awayY=$py-$bwNow[1];$awayLength=[Math]::Sqrt($awayX*$awayX+$awayY*$awayY)
 if($awayLength -lt 1){throw 'Rear stance has no clear outward direction'}
 $nx=$px+$awayX/$awayLength*$shift*70.;$ny=$py+$awayY/$awayLength*$shift*70.
 $script:ShotReport.stance.rearReachCorrections+=,@{pass=$reachPass;predictedRawTarget=$pred.target_pos;predictedHeadDistance=[Math]::Sqrt($distance2);requestedOutwardMeters=$shift;referenceBefore=@($px,$py);referenceTarget=@($nx,$ny)}
 Send-Game @(("player.SetPos X {0:F4}" -f $nx),("player.SetPos Y {0:F4}" -f $ny))|Out-Null
 $outwardUsed+=$shift;Start-Sleep -Milliseconds 650
 Face-PoolItem 8
 $e=Get-PoolEquipment;$a=Get-Addon;$ball=$e.items[8].tracking;$dx=$ball[0]-$a.nativeHeadTracking[0];$dz=$ball[2]-$a.nativeHeadTracking[2];$n=[Math]::Sqrt($dx*$dx+$dz*$dz)
 if($n -lt .1){throw 'Restaged ball direction invalid'}
 $axis=@(($dx/$n*.9928),-.12,($dz/$n*.9928));$script:ShotForward=@(($dx/$n),0.,($dz/$n))
 for($realign=0;$realign -lt 3;$realign++){
  $af=(& python "$PSScriptRoot\pool-equipment-pose.py" align --hand R --axis $axis[0] $axis[1] $axis[2] --max-angle 15)|ConvertFrom-Json
  if($LASTEXITCODE -ne 0){throw 'Restaged cue alignment failed'}
  if($af.axis_error_degrees -lt 1){break}
  Send-ShotHand $af.keep_position $af.target_ypr 400 'realign after outward stance';Start-Sleep -Milliseconds 550
 }
 $target=@(($ball[0]-.12*$axis[0]),($ball[1]-.12*$axis[1]),($ball[2]-.12*$axis[2]))
}
$stallCount=0;$previousError=[double]::PositiveInfinity;$plateauAdjustments=0;$script:ShotReport.addressPlateaus=@()
for($i=0;$i -lt 38;$i++){
 $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" place --hand R --tip $target[0] $target[1] $target[2] --max-step .10 --gain .65)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Place failed'};$script:ShotReport.address+=,@{iteration=$i;error=$fit.tip_error_m;target=$fit.target_pos};Write-Output "Address $($fit.tip_error_m)";if($fit.tip_error_m -lt .007){break}
 if($previousError-$fit.tip_error_m -lt .001){$stallCount++}else{$stallCount=0}
 $previousError=$fit.tip_error_m
 if($stallCount -ge 3){
  $diag=(& python "$PSScriptRoot\pool-bot-sunny-motion.py" --arm-clamp)|ConvertFrom-Json
  if($LASTEXITCODE -ne 0){throw 'Address plateau: current native arm diagnostics unavailable'}
  $script:ShotReport.addressPlateaus+=,@{iteration=$i;error=$fit.tip_error_m;diagnostics=$diag}
  Save-Eyes ("pool-bot-address-plateau-{0}" -f $plateauAdjustments)|Out-Host
  $script:ShotReport.addressPlateaus|ConvertTo-Json -Depth 18|Set-Content "$script:Repo\work\pool-equipment\sunny-bot-address-plateaus.json"
  if(!$diag.clampProven){throw 'Address plateau is not proven native arm reach; stopped before raw chasing'}
  if($plateauAdjustments -ge 2){throw 'Native arm remains clamped after two bounded outward stance adjustments'}
  $px=Get-Native 'player.GetPos X';$py=Get-Native 'player.GetPos Y';$e=Get-PoolEquipment;$bworld=$e.items[8].world
  $wx=$px-$bworld[0];$wy=$py-$bworld[1];$wn=[Math]::Sqrt($wx*$wx+$wy*$wy)
  if($wn -lt 1){throw 'Plateau stance has no outward direction'}
  $nx=$px+$wx/$wn*.12*70.;$ny=$py+$wy/$wn*.12*70.
  Send-Game @(("player.SetPos X {0:F4}" -f $nx),("player.SetPos Y {0:F4}" -f $ny))|Out-Null
  Start-Sleep -Milliseconds 650
  Send-ShotHand @(.20,.4,-.55) $fit.keep_ypr 600 'restore neutral after proven arm clamp';Start-Sleep -Milliseconds 750
  Face-PoolItem 8;$e=Get-PoolEquipment;$a=Get-Addon;$ball=$e.items[8].tracking
  $dx=$ball[0]-$a.nativeHeadTracking[0];$dz=$ball[2]-$a.nativeHeadTracking[2];$n=[Math]::Sqrt($dx*$dx+$dz*$dz)
  if($n -lt .1){throw 'Plateau restage ball direction invalid'}
  $axis=@(($dx/$n*.9928),-.12,($dz/$n*.9928));$script:ShotForward=@(($dx/$n),0.,($dz/$n))
  for($realign=0;$realign -lt 3;$realign++){
   $af=(& python "$PSScriptRoot\pool-equipment-pose.py" align --hand R --axis $axis[0] $axis[1] $axis[2] --max-angle 15)|ConvertFrom-Json
   if($LASTEXITCODE -ne 0){throw 'Plateau restage alignment failed'}
   if($af.axis_error_degrees -lt 1){break}
   Send-ShotHand $af.keep_position $af.target_ypr 400 'realign after proven clamp';Start-Sleep -Milliseconds 550
  }
  $target=@(($ball[0]-.12*$axis[0]),($ball[1]-.12*$axis[1]),($ball[2]-.12*$axis[2]))
  $plateauAdjustments++;$stallCount=0;$previousError=[double]::PositiveInfinity
  continue
 }
 $p=$fit.target_pos;$r=$fit.keep_ypr
 Send-ShotHand $p $r 450 'address cue';Start-Sleep -Milliseconds 570
}
$visible=Read-ShotCue
if($visible.ref -ne $script:ShotReport.reference){throw 'Held cue identity changed during address'}
$visibleError=0.;$axisDot=0.;for($j=0;$j -lt 3;$j++){$visibleError+=[Math]::Pow($visible.tip[$j]-$target[$j],2);$axisDot+=$visible.axis[$j]*$axis[$j]}
$visibleError=[Math]::Sqrt($visibleError);$script:ShotReport.visibleAddressError=$visibleError;$script:ShotReport.visibleAxisDot=$axisDot
Assert-Equal ($visibleError -lt .012 -and $axisDot -gt .9986) $true 'Visible native cue fits address within12mm and3degrees'|Out-Host
Save-Eyes 'pool-player-longrail-address' 
Assert-Equal ($visibleError -lt .012) $true 'Native cue reaches the current match ball from outside the rail'
# Match the measured native MCP palm plane to the rail, preserving Sunny timing
# calibration. Right grip stays on its verified native cue socket.
$bridgeFit=(& python "$PSScriptRoot\pool-bot-sunny-motion.py" --bridge)|ConvertFrom-Json
if($LASTEXITCODE -ne 0){throw 'Sunny bridge calibration failed'}
$bridgeFit|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\pool-equipment\sunny-bot-bridge-fit.json"
if($bridgeFit.requiresCueElevation){
 $axis=$bridgeFit.requiredCueAxis
 for($elevate=0;$elevate -lt 4;$elevate++){
  $ef=(& python "$PSScriptRoot\pool-equipment-pose.py" align --hand R --axis $axis[0] $axis[1] $axis[2] --max-angle 10)|ConvertFrom-Json
  if($LASTEXITCODE -ne 0){throw 'Measured rail bridge inclination failed'}
  if($ef.axis_error_degrees -lt .5){break}
  Send-ShotHand $ef.keep_position $ef.target_ypr 450 'raise cue for measured rail support';Start-Sleep -Milliseconds 600
 }
 $e=Get-PoolEquipment;$ball=$e.items[8].tracking
 $target=@(($ball[0]-.12*$axis[0]),($ball[1]-.12*$axis[1]),($ball[2]-.12*$axis[2]))
 for($elevate=0;$elevate -lt 8;$elevate++){
  $ef=(& python "$PSScriptRoot\pool-equipment-pose.py" place --hand R --tip $target[0] $target[1] $target[2] --max-step .08 --gain .65)|ConvertFrom-Json
  if($LASTEXITCODE -ne 0){throw 'Rail inclination address unavailable'}
  if($ef.tip_error_m -lt .007){break}
  Send-ShotHand $ef.target_pos $ef.keep_ypr 450 'address elevated native cue';Start-Sleep -Milliseconds 600
 }
 $bridgeFit=(& python "$PSScriptRoot\pool-bot-sunny-motion.py" --bridge)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Elevated bridge support verification failed'}
 $bridgeFit|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\pool-equipment\sunny-bot-bridge-fit.json"
}
if(!$bridgeFit.supportClear){throw 'Native bridge lacks measured table support/skin clearance; no hand approach attempted'}
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
$leftRest=$s.handL.pos;$leftAngles=$bridgeFit.target_ypr
function Send-BridgeHand([double[]]$p,[double[]]$r,[int]$ms){
 $state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $reach=0.;for($j=0;$j -lt 3;$j++){$reach+=[Math]::Pow($p[$j]-$state.head.pos[$j],2)}
 $lateral=$p[0]*(-$script:ShotForward[2])+$p[2]*$script:ShotForward[0]
 if([Math]::Sqrt($reach) -gt .9 -or [Math]::Abs($lateral) -gt .65){throw 'Sunny bridge exceeds anatomical reach'}
 Send-XR @(("hand l to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} {6}" -f $p[0],$p[1],$p[2],$r[0],$r[1],$r[2],$ms))
}
Send-BridgeHand $leftRest $leftAngles 550;Start-Sleep -Milliseconds 700
$script:ShotReport.bridgeApproach=@()
for($bridgePass=0;$bridgePass -lt 6;$bridgePass++){
 $e=Get-PoolEquipment;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $delta=@(0.,0.,0.);$gap=0.
 for($j=0;$j -lt 3;$j++){$delta[$j]=$bridgeFit.target_palm[$j]-$e.palms[0][$j];$gap+=$delta[$j]*$delta[$j]}
 $gap=[Math]::Sqrt($gap)
 $script:ShotReport.bridgeApproach+=,@{pass=$bridgePass;targetPalm=$bridgeFit.target_palm;actualPalm=$e.palms[0];rawController=$s.handL.pos;gapMeters=$gap;handPoseQpc=$e.handPoseQpc}
 if($gap -lt .025){break}
 $gain=[Math]::Min(.85,.45/[Math]::Max(.001,$gap));$p=@(0.,0.,0.)
 for($j=0;$j -lt 3;$j++){$p[$j]=$s.handL.pos[$j]+$gain*$delta[$j]}
 Send-BridgeHand $p $leftAngles 650;Start-Sleep -Milliseconds 800
}
$e=Get-PoolEquipment;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
$gap=0.;for($j=0;$j -lt 3;$j++){$gap+=[Math]::Pow($bridgeFit.target_palm[$j]-$e.palms[0][$j],2)}
$script:ShotReport.bridge=@{fit=$bridgeFit;actualPalm=$e.palms[0];rawController=$s.handL.pos;residualMeters=[Math]::Sqrt($gap)}
Save-Eyes 'pool-bot-sunny-bridge'|Out-Host
# Recheck the actual MCP plane after native IK/hover has settled.
$script:ShotReport.bridge.planeApproach=@()
for($planePass=0;$planePass -lt 3;$planePass++){
 $plane=(& python "$PSScriptRoot\pool-bot-sunny-motion.py" --native-plane)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Native bridge palm plane unavailable'}
 $script:ShotReport.bridge.planeApproach+=,$plane
 if($plane.backNormalUpDegrees -lt 12 -and $plane.fingerForwardDegrees -lt 15){break}
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $leftAngles=$plane.target_ypr
 Send-BridgeHand $s.handL.pos $leftAngles 450;Start-Sleep -Milliseconds 600
}
# Native fingers/physics define the actual bridge channel. The NPC palm
# target is approach guidance, not a demand to penetrate the native rail.
$channelPrevious=[double]::PositiveInfinity;$channelStall=0;$script:ShotReport.bridge.channelApproach=@()
for($channelPass=0;$channelPass -lt 6;$channelPass++){
 $channel=(& python "$PSScriptRoot\pool-bot-sunny-motion.py" --native-channel)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Current native thumb/index bridge channel unavailable'}
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $script:ShotReport.bridge.nativeChannel=$channel
 $script:ShotReport.bridge.channelApproach+=,@{pass=$channelPass;channel=$channel;rawController=$s.handL.pos}
 $channel|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\pool-equipment\sunny-bot-native-channel.json"
 if($channel.perpendicularGapMeters -lt .012){break}
 if($channelPrevious-$channel.perpendicularGapMeters -lt .001){$channelStall++}else{$channelStall=0}
 if($channelStall -ge 3){throw 'Native left bridge channel is constrained; stopped without changing the addressed right cue'}
 $channelPrevious=$channel.perpendicularGapMeters
 $gain=.85;$p=@(0.,0.,0.);$step=@(0.,0.,0.)
 for($j=0;$j -lt 3;$j++){$step[$j]=$gain*($channel.nearestShaftTracking[$j]-$channel.nativeChannelTracking[$j])}
 # Native collision may clamp a hand whose raw request remains below cloth.
 # Remove that measured input dead zone only when the target moves upward.
 $deadZoneRecovery=0.
 if($step[1] -gt 0 -and $channel.upwardCollisionDeadZoneMeters -gt .005){
  $deadZoneRecovery=$channel.upwardCollisionDeadZoneMeters
  $step[1]+=$deadZoneRecovery
 }
 $stepLength=[Math]::Sqrt($step[0]*$step[0]+$step[1]*$step[1]+$step[2]*$step[2])
 $stepScale=[Math]::Min(1.,.06/[Math]::Max(.001,$stepLength))
 for($j=0;$j -lt 3;$j++){$p[$j]=$s.handL.pos[$j]+$stepScale*$step[$j]}
 $script:ShotReport.bridge.channelApproach[-1].deadZoneRecoveryMeters=$deadZoneRecovery
 $script:ShotReport.bridge.channelApproach[-1].commandStepMeters=$step
 $script:ShotReport.bridge.channelApproach[-1].commandStepScale=$stepScale
 # Empty left hand follows actual channel error; preserve proven right pose.
 Send-BridgeHand $p $leftAngles 450;Start-Sleep -Milliseconds 600
}

$channel=(& python "$PSScriptRoot\pool-bot-sunny-motion.py" --native-channel)|ConvertFrom-Json
if($LASTEXITCODE -ne 0){throw 'Native bridge final geometry unavailable'}
$script:ShotReport.bridge.nativeChannel=$channel
$channel|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\pool-equipment\sunny-bot-native-channel.json"
Save-Eyes 'pool-bot-native-channel'|Out-Host
Assert-Equal ($channel.ref -eq $script:ShotReport.reference -and $channel.perpendicularGapMeters -lt .012 -and $channel.supportSurfacePresent -and $channel.nativeArmReachRatio -le .995 -and $channel.nativePalmPlane.backNormalUpDegrees -lt 12 -and $channel.nativePalmPlane.fingerForwardDegrees -lt 15) $true 'Visible native cue passes through measured thumb-index channel within12mm'
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
$postBridgeCue=Read-ShotCue;$postBridgeError=0.;$postBridgeDot=0.
for($j=0;$j -lt 3;$j++){$postBridgeError+=[Math]::Pow($postBridgeCue.tip[$j]-$target[$j],2);$postBridgeDot+=$postBridgeCue.axis[$j]*$axis[$j]}
$script:ShotReport.bridge.postBridgeCueErrorMeters=[Math]::Sqrt($postBridgeError)
$script:ShotReport.bridge.postBridgeCueAxisDot=$postBridgeDot
Assert-Equal ($postBridgeCue.ref -eq $script:ShotReport.reference -and [Math]::Sqrt($postBridgeError) -lt .012 -and $postBridgeDot -gt .9986) $true 'Native cue still fits address after bridge placement'
$leftBridge=$s.handL.pos;$rightAddress=$s.handR.pos;$rightAngles=$s.handR.ypr
$motionSpec=@{pid=$script:ShotPid;ref=$script:ShotReport.reference;axis=$axis;forward=$script:ShotForward;head=$s.head.pos;rightAddress=$rightAddress;rightYpr=$rightAngles;leftRest=$leftRest;leftBridge=$leftBridge;leftYpr=$leftAngles;addressGap=.12}
$specPath="$script:Repo\work\pool-equipment\sunny-bot-motion-spec.json"
$motionSpec|ConvertTo-Json -Depth 10|Set-Content $specPath
& python "$PSScriptRoot\pool-bot-sunny-motion.py" --spec $specPath --out "$script:Repo\work\pool-equipment\sunny-bot-motion-plan.json"
if($LASTEXITCODE -ne 0){throw 'Sunny motion whole-path preflight failed'}
$plan=Get-Content "$script:Repo\work\pool-equipment\sunny-bot-motion-plan.json" -Raw|ConvertFrom-Json
Send-BridgeHand $leftRest $leftAngles 700
Send-ShotHand $plan.samples[0].right $rightAngles 700 'Sunny stroke start';Start-Sleep -Milliseconds 850
$before=(Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json).shots
Assert-Equal $before $script:ShotReport.initialShots 'No native shot occurred during off-camera setup'|Out-Host
$trace=Start-Process python.exe -ArgumentList @("$PSScriptRoot\pool-render-contact-trace.py",'--seconds','25','--hz','60','--out',"$script:Repo\evidence\pool-match-contact.json") -WindowStyle Hidden -PassThru
$script:events.Clear();Start-Take 'player-match-complete' 30
try{
 Mark 'Your shot � Sunny technique'
 & python "$PSScriptRoot\pool-bot-sunny-motion.py" --spec $specPath --play --out "$script:Repo\work\pool-equipment\sunny-bot-motion-play.json"
 if($LASTEXITCODE -ne 0){throw 'Sunny controller motion failed'}
 Start-Sleep -Seconds 2
 $m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
 Assert-Equal ($m.shots -eq $before+1) $true 'Player hits the next shot in the same native Sunny match'
 $m|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\pool-equipment\player-match-complete-result.json"
 Mark 'Watch the balls roll';Start-Sleep -Seconds 5;Finish-Take
}finally{Stop-Take}


if(!$trace.WaitForExit(10000)){throw 'Bounded match trace did not finish'}
if($trace.ExitCode -ne 0){throw 'Read-only contact trace failed'}
$contact=Get-Content "$script:Repo\evidence\pool-match-contact.json" -Raw|ConvertFrom-Json
if($contact.pid -ne $script:ShotPid){throw 'Contact evidence belongs to a different session'}
$nearest=[double]::PositiveInfinity;$contactSamples=0
foreach($row in $contact.rows){
 if($row.error -or !$row.ball.identityStable -or !$row.ball.rootStable -or $row.ball.rootCenter.Count -ne 3){continue}
 foreach($slot in $row.slots){
  if($slot.refID -ne $script:ShotReport.reference -or !$slot.identityStable -or !$slot.rootStable -or $slot.leafTip.Count -ne 3){continue}
  $gap=0.;for($j=0;$j -lt 3;$j++){$gap+=[Math]::Pow($slot.leafTip[$j]-$row.ball.rootCenter[$j],2)}
  $nearest=[Math]::Min($nearest,[Math]::Sqrt($gap));$contactSamples++
 }
}
$script:ShotReport.contactSamples=$contactSamples;$script:ShotReport.nearestVisibleLeafToBallGameUnits=$nearest
# 2.667gu ball radius plus bounded asynchronous60Hz sampling allowance.
# This corroborates the native shot counter; final-eye review remains required.
Assert-Equal ($contactSamples -gt 0 -and $nearest -lt 5.) $true 'Actual render-leaf tip approaches cueball within5game units'|Out-Host
$script:ShotReport.pass=$true
} catch {$script:ShotReport.error=$_.Exception.Message;throw}
finally {
 $script:ShotReport.finished=[DateTime]::UtcNow.ToString('o')
 $script:ShotReport|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\pool-equipment\player-stance-report.json"
}

