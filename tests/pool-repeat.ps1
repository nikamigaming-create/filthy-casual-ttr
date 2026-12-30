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
Send-XR @('btn b press 200')
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Exit initial dialogue match'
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


& "$PSScriptRoot/pool-smoke.ps1"
