. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_Settlement_PlayerBase')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 500}
Park-Hands
Assert-Equal (Get-Native 'player.GetDead') 0 'Newer player-save copy is alive'
Send-Game @('player.SetWeaponOut 0','set GameHour to 12','player.SetPosEx -56000 -79000 6000')|Out-Null
Start-Sleep -Seconds 3
$ref=Get-Native 'player.PlaceAtMe VCrFarmBigHorner 1'
$id=('{0:X8}' -f ([long]$ref -band 4294967295))
$px=Get-Native 'player.GetPos X';$py=(Get-Native 'player.GetPos Y')+100;$pz=(Get-Native 'player.GetPos Z')+5
Send-Game @("$id.SetPosEx $px $py $pz","$id.SetAngle Z 0","player.MoveTo $id 100 0 0",'player.SetAngle Z 270')|Out-Null
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'player.GetDead') 0 'Character alive beside recording Bighorner'
Send-Game @('save "FC_Bighorner_Record"')|Out-Null;Start-Sleep -Seconds 2
Assert-Equal (Test-Path 'D:\TTWVR\MO2\profiles\TTWVR - Addon QA\saves\FC_Bighorner_Record.fos') $true 'Recording save exists on disk'
Send-Game @('load FC_Bighorner_Record')|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Assert-Equal (Get-Native 'player.GetDead') 0 'Recording save reloads alive'
$ride=Get-Content "$script:Session\bighorner-state.json" -Raw|ConvertFrom-Json
Assert-Equal ([long]$ride.ref -eq ([long]$ref -band 4294967295)) $true 'Prepared Bighorner is recognized as the nearby ride candidate'
Assert-Equal $ride.active $false 'Recording starts on foot before mounting'
Save-Eyes 'bighorner-player-ready'
@{save='FC_Bighorner_Record';animal=$id;ride=$ride}|ConvertTo-Json -Depth 6|Set-Content "$script:Repo\work\settlement-vr\riding-ready.json"
