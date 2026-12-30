. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','btn a press 150')
Send-Game @('load FC_Base_Fleet_Ready')|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 140');Start-Sleep -Milliseconds 500}
Park-Hands
$audit=[ordered]@{}
foreach($expr in @('GetStage aaaSettlementMainQuest','aaaSettlementMainQuest.WaterWellPlaced','aaaSettlementMainQuest.SuppliesStoragePlaced','aaaSettlementMainQuest.FortHQPlaced','aaaSettlementMainQuest.FortHQDoorPlaced','aaaSettlementMainQuest.BarracksPlaced','aaaSettlementMainQuest.PatrolMarkersPlaced','aaaSettlementMainQuest.MarketPlaced','aaaSettlementDaysCounter.guardcount','aaaSettlementDaysCounter.citizencount','aaaSettlementPlayerMenuLogic.menuenabled','aaaSettlementMainLogic.Stage','aaaObjectPlaceingQuest.Stage','player.GetItemCount aaaSettlementWaterWellING','player.GetItemCount aaaSettlementSuppliesStorageING','player.GetItemCount aaaSettlementPlayerHomeING','player.GetItemCount aaaSettlementPlayerHomeDoorING','player.GetItemCount aaaSettlementBarracksING','player.GetItemCount aaaSettlementMarketING')){
 $audit[$expr]=Get-Native $expr
 Write-Output "$expr = $($audit[$expr])"
}
$audit|ConvertTo-Json|Set-Content "$script:Repo\work\base-save-native-audit.json"
