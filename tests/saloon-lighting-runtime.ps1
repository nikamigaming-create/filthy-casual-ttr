. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -10 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','TogglePipBoyLight 0','coc GSProspectorSaloonInterior')|Out-Null
Start-Sleep -Seconds 8
Assert-Equal (Get-Native 'player.GetInCell GSProspectorSaloonInterior') 1 'Inside the actual Prospector Saloon'
Assert-Equal (Get-Addon).worldLighting.requested 3 'Shadows and volumes remain enabled'
Save-Eyes 'saloon-lighting-entry'|Out-Null
foreach($yaw in @(-90,0,90,180)){
 Send-XR "head to 0 1.1 0 $yaw -12 0 1200";Start-Sleep -Seconds 2
 Save-Eyes "saloon-lighting-look-$yaw"|Out-Null
}
$ready=Join-Path $script:Repo 'work\saloon-review-ready'
$done=Join-Path $script:Repo 'work\saloon-review-done'
if(Test-Path -LiteralPath $done){Remove-Item -LiteralPath $done}
Set-Content -LiteralPath $ready 'Ready for bounded native movement review'
$until=[DateTime]::UtcNow.AddSeconds(110)
while(!(Test-Path -LiteralPath $done) -and [DateTime]::UtcNow -lt $until){Start-Sleep -Milliseconds 300}
(Get-Addon)|Select-Object worldLighting,roomLightSources|ConvertTo-Json -Depth 5|Set-Content "$script:Repo\work\saloon-lighting-runtime.json"
