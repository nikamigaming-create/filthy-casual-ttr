. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -12 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null
Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 3
$a=Get-Addon
Assert-Equal $a.heightMenu $false 'Scene evidence has no settings overlay'
Assert-Equal $a.worldLighting.requested 1 'Scene check uses shadows without volumetrics'
foreach($yaw in 90,180,270,360){Send-XR "head to 0 1.1 0 $yaw -12 0 1800";Start-Sleep -Milliseconds 2300}

. "$PSScriptRoot\runtime-helpers.ps1"
Send-Game 'load SC_QA_scope_autosave'|Out-Null
Start-Sleep -Seconds 12
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0')|Out-Null
for($i=0;$i -lt 12;$i++){
 Start-Sleep -Seconds 1
 $a=Get-Addon
 $a|Select-Object pid,worldLighting,shadowBudget|ConvertTo-Json -Depth 5|Set-Content "$script:Repo\work\shadow-budget-runtime.json"
 if($a.worldLighting.overflowFailures -gt 0){throw ('Shadow budget failure '+($a.shadowBudget|ConvertTo-Json -Compress))}
}
Write-Output 'PASS full-turn and reload retain scene coverage.'
