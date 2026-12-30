. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -20 0')
Send-Game @('scof "FC-pool-compile.txt"','load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
for($i=0;$i -lt 3 -and (Get-Addon).nativeTopMenu -eq 1001;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 600}
Park-Hands
Send-Game @('Ar_Dump (DialogResponseRelatedGetAll 00104E7E 1)')|Out-Null
Send-Game @('coc GSProspectorSaloonInterior')|Out-Null
Start-Sleep -Seconds 5
Assert-Equal (Get-Native 'SunnyRef.GetParentCell') 1073541 'Sunny is in the saloon'
Send-Game @('player.MoveTo 00104E85 100 0 0','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
foreach($expr in @('GetFormFromMod "Filthy Casual Pool.esp" "000800"','GetFormFromMod "Filthy Casual Pool.esp" "000804"','GetQuestRunning (GetFormFromMod "Filthy Casual Pool.esp" "000804")','SunnyRef.GetIsID GSSunnySmiles','SunnyRef.GetInCell GSProspectorSaloonInterior')){"$expr = $(Get-Native $expr)"}
Send-Game @('expr SunnyRef.Activate player')|Out-Null
Start-Sleep -Seconds 6
$a=Get-Addon
$a|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\evidence\pool-sunny-dialogue-state.json"
$a|Select-Object nativeTopMenu,speakerTracking,nativeHeadTracking,speakerNameActive|ConvertTo-Json -Compress
$dx=$a.speakerTracking[0]-$a.nativeHeadTracking[0];$dz=$a.speakerTracking[2]-$a.nativeHeadTracking[2]
$yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
Send-XR @("head pose 0 1.1 0 $yaw 0 0")
Start-Sleep -Milliseconds 500
Save-Eyes 'pool-sunny-dialogue'
Send-XR @('btn a press 200')
$startDeadline=[DateTime]::UtcNow.AddSeconds(5)
do {Start-Sleep -Milliseconds 150;$started=Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$started -and [DateTime]::UtcNow -lt $startDeadline)
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Native Sunny pool dialogue starts the match'

Assert-Equal (Get-Native 'SunnyRef.GetDialogueTarget') 0 'Native conversation released before filming'
$deadline=[DateTime]::UtcNow.AddSeconds(18)
do {
 Start-Sleep -Milliseconds 100
 $npc=Get-Content "$script:Session/pool-opponent.json" -Raw|ConvertFrom-Json
}while((!$npc.planned -or !$npc.target[0]) -and [DateTime]::UtcNow -lt $deadline)
if(!$npc.planned){throw 'Sunny did not plan a shot'}
# Establish the spectator position during her walk, before the authored lean.
Send-Game @('Call ({ref marker} => player.MoveTo marker 85 -20 0) (PlayerRef.AuxVarGetRef "_FC_PoolMarker")')|Out-Null
Send-XR @('hand l grip pos -0.4 0.2 0.2','hand r grip pos 0.4 0.2 0.2')
Start-Sleep -Milliseconds 350
$t=Get-Content "$script:Session/pool-tracking.json" -Raw|ConvertFrom-Json
$a=Get-Addon
$dx=$t.ball[0]-1.00*$t.forward[0]-$a.nativeHeadTracking[0]
$dz=$t.ball[2]-1.00*$t.forward[2]-$a.nativeHeadTracking[2]
$dy=$t.ball[1]+.25-$a.nativeHeadTracking[1]
$yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
$pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
Send-XR @("head pose 0 1.1 0 $yaw $pitch 0",'video on 30')

. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'outputs\pool-match'
New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:events=[Collections.Generic.List[object]]::new()
Start-Take 'sunny-match-framed' 120
try {
 Mark "Sunny's opening shot"
 Start-Sleep -Seconds 12
 $pool=Get-Content "$script:Session\pool-state.json" -Raw|ConvertFrom-Json
 Assert-Equal ($pool.shots -ge 1) $true 'Sunny makes a real shot in this recorded match'
 $deadline=[DateTime]::UtcNow.AddSeconds(40)
 do {
  Start-Sleep -Milliseconds 250
  $pool=Get-Content "$script:Session\pool-state.json" -Raw|ConvertFrom-Json
 }while(($pool.turn -ne 0 -or $pool.moving) -and [DateTime]::UtcNow -lt $deadline)
 Assert-Equal $pool.turn 0 'The same match advances to the player turn'
 Assert-Equal $pool.moving 0 'Balls have settled before approaching the shot'
 $beforeShots=$pool.shots
 Mark 'Approach the next shot'
 # Stage the viewing position at the closest rail, not through a saved shot.
 $tx=Get-Native 'Call ({ref t} => t.GetPos X) (StringToRef "00107D7B")'
 $ty=Get-Native 'Call ({ref t} => t.GetPos Y) (StringToRef "00107D7B")'
 $tz=Get-Native 'Call ({ref t} => t.GetPos Z) (StringToRef "00107D7B")'
 $tyaw=(Get-Native 'Call ({ref t} => t.GetAngle Z) (StringToRef "00107D7B")')*[Math]::PI/180
 $cs=[Math]::Cos($tyaw);$sn=[Math]::Sin($tyaw)
 $dx=$pool.ball[0]-$tx;$dy=$pool.ball[1]-$ty
 $bx=$dx*$cs-$dy*$sn;$by=$dx*$sn+$dy*$cs
 $dist=@(($bx+109.7778),(112.4444-$bx),($by+56), (55.1111-$by))
 $side=0;for($i=1;$i -lt 4;$i++){if($dist[$i] -lt $dist[$side]){$side=$i}}
 $local=@(@(1,0),@(-1,0),@(0,1),@(0,-1))[$side]
 $axis=@(($local[0]*$cs+$local[1]*$sn),(-$local[0]*$sn+$local[1]*$cs),0)
 $px=$pool.ball[0]-$axis[0]*([Math]::Max(86, $dist[$side]+31));$py=$pool.ball[1]-$axis[1]*([Math]::Max(86, $dist[$side]+31))
 Send-Game @(("player.SetPos X {0:F3}" -f $px),("player.SetPos Y {0:F3}" -f $py),("player.SetPos Z {0:F3}" -f ($tz-29)))|Out-Null
 Send-XR @('grip l 0','grip r 0','head pose 0 .70 0 0 -65 0','hand l grip pose -.15 .4 -.55 0 0 0','hand r grip pose .15 .4 -.15 0 0 0')
 Start-Sleep -Milliseconds 900

 # Turn the native body/reference space with ordinary stick input. Turning
 # only the HMD leaves the rig facing sideways and makes the rear hand fail.
 for($turn=0;$turn -lt 5;$turn++){
  $a=Get-Addon;$t=Get-Content "$script:Session\pool-tracking.json" -Raw|ConvertFrom-Json
  $dx=$t.ball[0]-$a.nativeHeadTracking[0];$dz=$t.ball[2]-$a.nativeHeadTracking[2]
  $bearing=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
  Write-Output ("Native target bearing: {0:F1}" -f $bearing)
  if([Math]::Abs($bearing) -lt 20){break}
  $direction=-[Math]::Sign($bearing)
  Send-XR @("stick r $direction 0");Start-Sleep -Milliseconds 180
  Send-XR @('stick r center');Start-Sleep -Milliseconds 650
 }
 Assert-Equal ([Math]::Abs($bearing) -lt 20) $true 'Native snap turn aligns the body with the shot'

 # This is a camera staging cut, not a walking demonstration. Verify the
 # native collision resolver has kept the capsule at the intended clear pose.
 $ax=Get-Native 'player.GetPos X';$ay=Get-Native 'player.GetPos Y';$az=Get-Native 'player.GetPos Z'
 $bodyError=[Math]::Sqrt(($ax-$px)*($ax-$px)+($ay-$py)*($ay-$py))
 Assert-Equal ($bodyError -lt 3 -and [Math]::Abs($az-($tz-29)) -lt 3) $true 'The staged body remains outside table collision on the floor'
 @{intended=@($px,$py,($tz-29));actual=@($ax,$ay,$az);xyError=$bodyError}|ConvertTo-Json|Set-Content "$script:Guide\native-approach.json"
 $a=Get-Addon;$t=Get-Content "$script:Session\pool-tracking.json" -Raw|ConvertFrom-Json
 $dx=$t.ball[0]-$a.nativeHeadTracking[0];$dz=$t.ball[2]-$a.nativeHeadTracking[2]
 $range=[Math]::Sqrt($dx*$dx+$dz*$dz);$trackAxis=@(($dx/$range),0,($dz/$range))
 $hyaw=[Math]::Atan2(-$trackAxis[0],-$trackAxis[2])*180/[Math]::PI
 Send-XR @(("head to {0:F3} .70 {1:F3} {2:F3} -65 0 1000" -f $([double]0),$([double]0),$hyaw),"hand l grip rot $hyaw 0 0","hand r grip rot $hyaw 0 0",'touch l index on','touch r index on','thumbrest l on','thumbrest r on')
 Send-XR @('grip l 1','grip r 1');Start-Sleep -Milliseconds 1200
 # Keep a reachable bridge hand; fit the cue through that actual palm and
 # the ball, as in the native practice capture. Never force the bridge past IK.
 Send-XR @('hand l curve grip .15 0 -.50 0 0 0 1000 0 .015 0')
 Start-Sleep -Milliseconds 1200
 for($attempt=0;$attempt -lt 10;$attempt++){
  $t=Get-Content "$script:Session\pool-tracking.json" -Raw|ConvertFrom-Json
  $range=0;$trackAxis=@(0,0,0)
  for($j=0;$j -lt 3;$j++){$trackAxis[$j]=$t.ball[$j]-$t.left[$j];$range+=$trackAxis[$j]*$trackAxis[$j]}
  $range=[Math]::Sqrt($range)
  for($j=0;$j -lt 3;$j++){$trackAxis[$j]/=$range}
  $hyaw=[Math]::Atan2(-$trackAxis[0],-$trackAxis[2])*180/[Math]::PI
  $re=0;for($j=0;$j -lt 3;$j++){$re+=[Math]::Pow($t.ball[$j]-$trackAxis[$j]*99/70-$t.right[$j],2)}
  if($re -lt .0001){break}
  $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
  $p=@(0,0,0);for($j=0;$j -lt 3;$j++){$p[$j]=$s.handR.pos[$j]+[Math]::Clamp(.6*($t.ball[$j]-$trackAxis[$j]*99/70-$t.right[$j]),-.16,.16)}
  Send-XR @(("hand r curve grip {0:F5} {1:F5} {2:F5} {3:F3} 0 0 800 0 .015 0" -f $p[0],$p[1],$p[2],$hyaw))
  Start-Sleep -Milliseconds 900
 }
 $t|ConvertTo-Json -Depth 6|Set-Content "$script:Guide\player-address-tracking.json"
 Get-Content "$script:Session\state.json"|Set-Content "$script:Guide\player-address-xr.json"
 $sep=0;for($j=0;$j -lt 3;$j++){$sep+=[Math]::Pow($t.left[$j]-$t.right[$j],2)}
 $sep=[Math]::Sqrt($sep)
 Write-Output ("Cue line residual {0:F3}m; actual hand separation {1:F3}m" -f [Math]::Sqrt($re),$sep)
 Assert-Equal ([Math]::Sqrt($re) -lt .025 -and $sep -gt .2 -and $sep -lt 1.1) $true 'Actual bridge and rear palms align cue with the ball'
 Mark 'Your shot in the same match' 
 Save-Eyes 'pool-match-player-address'
 Start-Sleep -Seconds 2
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $p=@(0,0,0);for($j=0;$j -lt 3;$j++){$p[$j]=$s.handR.pos[$j]+$trackAxis[$j]*.16}
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} 0 0 500" -f $p[0],$p[1],$p[2],$hyaw))
 Start-Sleep -Milliseconds 900
 Send-XR @('grip r 0','grip l 0','hand r curve grip .28 .2 -.15 0 -15 0 1500 .02 -.02 0','hand l curve grip -.28 .2 -.15 0 -15 0 1500 -.02 -.02 0')
 Start-Sleep -Milliseconds 1800
 $pool=Get-Content "$script:Session\pool-state.json" -Raw|ConvertFrom-Json
 Assert-Equal $pool.shots ($beforeShots+1) 'Physical player stroke increments the same Sunny match once'
 Mark 'Watch the balls finish the shot'
 Start-Sleep -Seconds 6
 Save-Eyes 'pool-match-player-result'
 $pool|ConvertTo-Json -Depth 6|Set-Content "$script:Guide\match-result.json"
 Mark 'Finished'
 Finish-Take
}finally{
 Stop-Take
 Send-XR @('grip l 0','grip r 0','btn b press 200')
 Start-Sleep -Milliseconds 900
}
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Recorded match exits cleanly'
