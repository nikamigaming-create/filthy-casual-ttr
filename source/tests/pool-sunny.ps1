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
Assert-Equal (Get-Native 'SunnyRef.GetDialogueTarget') 0 'Native dialogue released before camera reposition'
Start-Sleep -Milliseconds 750
Send-Game @('player.MoveTo 00107D7B 150 0 -24')|Out-Null
Start-Sleep -Milliseconds 250
$t=Get-Content "$script:Session\pool-tracking.json" -Raw|ConvertFrom-Json
$a=Get-Addon;$dx=$t.ball[0]-$a.nativeHeadTracking[0];$dz=$t.ball[2]-$a.nativeHeadTracking[2]
$yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
Send-XR @("head pose 0 1.1 0 $yaw -15 0")
$deadline=[DateTime]::UtcNow.AddSeconds(48)
$aimShot=$false
do {
 Start-Sleep -Milliseconds 120
 $pool=Get-Content "$script:Session\pool-state.json" -Raw|ConvertFrom-Json
 $npc=Get-Content "$script:Session\pool-opponent.json" -Raw|ConvertFrom-Json
 if(($npc.ready -or $npc.aligned) -and !$aimShot -and $npc.aimTime -lt 1.8 -and $pool.shots -eq 0){
  Send-Game @('sgtm 0.1')|Out-Null
  if($npc.ready){Assert-Equal (Get-Native 'SunnyRef.IsIdlePlayingEx (PlayerRef.AuxVarGetRef "*_FC_PoolIdle")') 1 'Authored cue pose is active before the strike'}
  Send-XR @('hand l grip pos -0.4 0.2 0.2','hand r grip pos 0.4 0.2 0.2')
  $actorYaw=(Get-Native 'SunnyRef.GetAngle Z')*[Math]::PI/180
  $cx=85*[Math]::Cos($actorYaw)-20*[Math]::Sin($actorYaw)
  $cy=-85*[Math]::Sin($actorYaw)-20*[Math]::Cos($actorYaw)
  Send-Game @(("player.MoveTo 00104E85 {0:F3} {1:F3} 0" -f $cx,$cy))|Out-Null
  Start-Sleep -Milliseconds 650
  $t=Get-Content "$script:Session/pool-tracking.json" -Raw|ConvertFrom-Json
  $a=Get-Addon
  $n=Get-Content "$script:Session/pool-opponent.json" -Raw|ConvertFrom-Json
  $dx=$n.look[0]-$a.nativeHeadTracking[0];$dz=$n.look[2]-$a.nativeHeadTracking[2]
  $dy=$n.look[1]-$a.nativeHeadTracking[1]
  $yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
  $pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
  Send-XR @("head pose 0 1.1 0 $yaw $pitch 0")
  Start-Sleep -Milliseconds 250
  Save-Eyes 'pool-sunny-aim';$aimShot=$true
  Send-Game @('sgtm 1')|Out-Null
  if($env:POOL_VIDEO -eq '1'){
   Send-XR @('video on 30')
   $gamePid=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
   & 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' "$script:Repo/tests/record-eyes.py" --pid $gamePid --out "$script:Repo/evidence/pool-sunny-stroke.mp4" --seconds 10 --fps 30
   if($LASTEXITCODE){throw 'Pool stroke recording failed'}
   Send-XR @('video off')
  }
 }
 if($pool.shots -ge 1){break}
}while([DateTime]::UtcNow -lt $deadline)
$npc|ConvertTo-Json -Compress
Assert-Equal $aimShot $true 'Captured Sunny before the cue strike'
Assert-Equal ($pool.shots -ge 1) $true 'Sunny reaches her shot and physically starts the break'
Save-Eyes 'pool-sunny-break'
if($env:POOL_FILM_ONLY -eq '1'){Send-XR @('btn b press 200');Start-Sleep -Seconds 1;return}
Send-XR @('btn b press 200')
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Exit Sunny match'
Assert-Equal (Get-Native 'Call ({ref marker} => marker.GetDisabled) (PlayerRef.AuxVarGetRef "_FC_PoolMarker")') 1 'Own approach marker disabled for reuse'

# Re-enter after the native introductory greeting has already been said.
Send-Game @('player.MoveTo 00104E85 100 0 0','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('expr SunnyRef.Activate player')|Out-Null
Start-Sleep -Seconds 5
$a=Get-Addon
$a|Select-Object nativeTopMenu,speakerTracking|ConvertTo-Json -Compress
$dx=$a.speakerTracking[0]-$a.nativeHeadTracking[0];$dz=$a.speakerTracking[2]-$a.nativeHeadTracking[2]
$yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
Send-XR @("head pose 0 1.1 0 $yaw 0 0")
Start-Sleep -Milliseconds 300
Save-Eyes 'pool-sunny-repeat'
# Native dialogue sorts previously used topics below the unvisited choices.
for($selection=0;$selection -lt 5;$selection++){
 Send-XR @('stick l 0 -1');Start-Sleep -Milliseconds 150
 Send-XR @('stick l center');Start-Sleep -Milliseconds 220
}
Save-Eyes 'pool-sunny-repeat-selected'
Send-XR @('btn a press 200')
$repeatDeadline=[DateTime]::UtcNow.AddSeconds(8)
do {Start-Sleep -Milliseconds 200;$repeatActive=Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$repeatActive -and [DateTime]::UtcNow -lt $repeatDeadline)
Assert-Equal $repeatActive 1 'Sunny pool choice works on the next conversation'
$markerBefore=Get-Native 'PlayerRef.AuxVarGetRef "_FC_PoolMarker"'
Send-XR @('btn b press 200')
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Exit repeat match'
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetRef "_FC_PoolMarker"') $markerBefore 'Same owned marker reused'

