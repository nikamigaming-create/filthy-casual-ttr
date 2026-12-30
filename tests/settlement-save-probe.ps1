. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_Vehicles_Stocked')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 500}
Park-Hands
foreach($expr in @('MenuMode','GetPlayerControlsDisabled','player.IsInCombat','player.GetDead','player.IsWeaponOut')){Write-Output ("$expr = "+(Get-Native $expr))}
Send-Game @('save "FC_Settlement_SaveProbe"')|Write-Output
Start-Sleep -Seconds 4
Save-Eyes 'settlement-save-probe'
Send-XR @('btn y press 180');Start-Sleep -Seconds 1
Save-Eyes 'settlement-pause-probe'
