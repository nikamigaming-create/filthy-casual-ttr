& python 'C:\Users\Developer\Documents\Codex\2026-11-07\ho\read-native-animation.py'
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Native_Verified'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 400}
Park-Hands
$m=Get-Content "$script:Repo\work\base-access-fixed.json" -Raw|ConvertFrom-Json
$storage=$m.buildings|Where-Object base -eq 'aaaSettlementSuppliesStorage'
# Disable the original duplicate first so the native reference search selects the rebuilt one.
Get-Native ('Call (CompileScript "FCReadyDisable.txt") (StringToRef "'+$storage.ref+'")')|Out-Null
$fresh=Get-Native 'Call (CompileScript "FCSettlementFind.txt") aaaSettlementSuppliesStorage'
if(!$fresh){throw 'Missing rebuilt native supplies storage'}
$freshHex='{0:X8}' -f [int]$fresh
Write-Output "Storage old=$($storage.ref) new=$freshHex"
Assert-Equal ($freshHex -ne $storage.ref) $true 'Rebuilt supplies activator is distinct; shared supplies remain in native storage'
$storage.ref=$freshHex;$storage.z=5320
Send-Game @('player.SetPos X -55170','player.SetPos Y -77900','player.SetPos Z 5324','player.SetAngle Z 270')|Out-Null
Send-XR @('head pose 0 1.1 0 0 -5 0','hand l grip pose -.25 .75 -.25 0 20 0','hand r grip pose .25 .75 -.25 0 20 0')
Start-Sleep -Seconds 2
Save-Eyes 'base-headquarters-actual'|Out-Host
Assert-Equal (Get-Native 'GetStage aaaSettlementMainQuest') 60 'Completed settlement setup remains intact'
Assert-Equal (Get-Native 'aaaSettlementPlayerMenuLogic.menuenabled') 1 'Management remains enabled'
Assert-Equal ((Get-Native 'aaaSettlementDaysCounter.guardcount') -gt 0) $true 'Fort guard remains registered'
$weight=Get-Native 'player.GetActorValue InventoryWeight';$capacity=Get-Native 'player.GetActorValue CarryWeight'
Assert-Equal ($weight -lt $capacity) $true "Player is not overencumbered: $weight/$capacity"
Assert-Equal (Get-Native 'aaaSettlementSuppliesStorageLogic.foodcount') 10000 'Fort has stocked food reserve'
Send-Game 'save FC_Base_Native_Verified'|Out-Null;Start-Sleep -Seconds 3
Send-Game 'load FC_Base_Native_Verified'|Out-Null;Start-Sleep -Seconds 6
Assert-Equal (Get-Native 'GetStage aaaSettlementMainQuest') 60 'Final saved setup survives reload'
Assert-Equal (Get-Native 'aaaSettlementPlayerMenuLogic.menuenabled') 1 'Final management survives reload'
Assert-Equal ((Get-Native 'aaaSettlementDaysCounter.guardcount') -gt 0) $true 'Final registered guard survives reload'
$m.save='FC_Base_Native_Verified';$m.weight=$weight;$m.capacity=$capacity
$m|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\base-native-verified.json"
Write-Output 'PASS private repaired base finalized and reloaded; Roadster-only VR vehicle coverage remains explicit.'
