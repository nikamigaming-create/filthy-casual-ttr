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
$dx=$t.ball[0]-.55*$t.forward[0]-$a.nativeHeadTracking[0]
$dz=$t.ball[2]-.55*$t.forward[2]-$a.nativeHeadTracking[2]
$dy=$t.ball[1]+.25-$a.nativeHeadTracking[1]
$yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
$pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
Send-XR @("head pose 0 1.1 0 $yaw $pitch 0",'video on 30')
$gamePid=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
& 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' "$script:Repo/tests/record-eyes.py" --pid $gamePid --out "$script:Repo/evidence/pool-sunny-stroke.mp4" --seconds 15 --fps 30
if($LASTEXITCODE){throw 'Sunny filming failed'}
Send-XR @('video off')
$pool=Get-Content "$script:Session/pool-state.json" -Raw|ConvertFrom-Json
Assert-Equal ($pool.shots -ge 1) $true 'Recorded complete physical Sunny shot'
Save-Eyes 'pool-sunny-film-end'
Send-XR @('btn b press 200');Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Film session exits normally'
