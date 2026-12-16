. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -15 0')
Send-Game @('scof "FC-pool-equipment-console.txt"','load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
for($i=0;$i -lt 3 -and (Get-Addon).nativeTopMenu -eq 1001;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 600}
Park-Hands
Send-Game @('coc GSProspectorSaloonInterior')|Out-Null
Start-Sleep -Seconds 5
Send-Game @('player.MoveTo 00107D7B 0 -160 -24','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('CloseAllMenus')|Out-Null
Start-Sleep -Seconds 2
for($i=0;$i -lt 5 -and (Get-Native 'MenuMode') -ne 0;$i++){Send-XR @('btn b press 180');Start-Sleep -Milliseconds 900}
$eq=Get-Content "$script:Session\pool-equipment.json" -Raw|ConvertFrom-Json
Assert-Equal $eq.available $true 'Exact-build native equipment observer is active'
Assert-Equal @($eq.items | Where-Object valid).Count 24 'All four cues, rack, chalk and sixteen balls have loaded native roots'
$eq|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\pool-equipment\first-live.json"
Save-Eyes 'pool-equipment-first'
$fn=Get-Native 'CompileScript "FilthyCasualPool/Start.txt"'
Assert-Equal ($fn -ne 0) $true 'Equipment match scripts compile'
Send-Game @('Call (CompileScript "FilthyCasualPool/Start.txt") 0')|Out-Null
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Practice starts using the real ball references'
Save-Eyes 'pool-equipment-practice'
Send-XR @('btn b press 200')
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'B releases practice cleanly'
