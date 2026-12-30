. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 180')
Send-Game @('load FC_RobCo_Fort_Showcase')|Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 140');Start-Sleep -Milliseconds 500}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 12')|Out-Null
$out=[ordered]@{}
foreach($expr in @('player.GetPos X','player.GetPos Y','player.GetPos Z','player.GetAV InventoryWeight','player.GetAV CarryWeight','PVHGeneralQuest.VertibirdHealth','PVHAmmoCrateREF.fECP','aaaSettlementMainLogic.SettlementStarted','aaaSettlementSuppliesStorageLogic.foodcount','GetRefVariable "CurrentCarRef" UmDriveQuest')){
 try {$out[$expr]=Get-Native $expr}catch{$out[$expr]=$_.ToString()}
}
$bases=@('aaaSettlementShackA','aaaSettlementShackB','aaaWFWorkbench','aaaWFPropClassicStreetDomeLampOn','aaaSettlementGuardTower','aaaSettlementBarracks','aaaSettlementMarket','aaaSettlementSuppliesStorage','aaaSettlementWaterWell')
$objects=@()
foreach($base in $bases){
 $n=Get-Native ('Call (CompileScript "FCSettlementFind.txt") '+$base)
 $hex=('{0:X8}' -f ([long]$n -band 4294967295));$p=@()
 if($n){for($i=0;$i -lt 4;$i++){$p+=Get-Native ('Call (CompileScript "FCSettlementValue.txt") (StringToRef "'+$hex+'") '+$i)}}
 $objects+=@{base=$base;ref=$hex;position=$p}
}
$out.objects=$objects
$out|ConvertTo-Json -Depth 6|Set-Content "$script:Repo\work\base-ready-probe.json"
Write-Output ($out|ConvertTo-Json -Depth 6)
Save-Eyes 'base-before-ready'|Out-Host
