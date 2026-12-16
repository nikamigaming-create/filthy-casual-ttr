. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game @('load FC_Base_Fleet_Ready')|Out-Null;Start-Sleep -Seconds 8
function Clear-Messages {
 for($i=0;$i -lt 8 -and (Get-Addon).menu;$i++) {Send-XR 'btn a press 140';Start-Sleep -Milliseconds 450}
}
Clear-Messages
Park-Hands
Send-Game @('player.SetPos X -55260','player.SetPos Y -77900','player.SetPos Z 5324','SetQuestDelay aaaSettlementMainQuest .1')|Out-Null
function Build-Plan([int]$Index,[double]$X,[double]$Y,[double]$Z,[double]$Yaw) {
 Send-Game @('set aaaWFFortBridge.iRebuild to 1','SetQuestDelay aaaWFFortBridge .01')|Out-Null
 Start-Sleep -Milliseconds 500
 $plan=Get-Native "ListGetNthForm aaaWFAllPlans $Index"
 Assert-Equal (Get-Native ('Call (CompileScript "FCReadyBuild.txt") '+"$Index ($X) ($Y) ($Z) ($Yaw)")) 1 "Native bridge accepted plan $Index"
 Start-Sleep -Milliseconds 700
 Clear-Messages
 Start-Sleep -Seconds 2
 Clear-Messages
 Assert-Equal (Get-Native ('player.GetItemCount (StringToRef "{0:X8}")' -f [int]$plan)) 0 "Native construction consumed plan $Index"
 Write-Output ('Setup stage='+(Get-Native 'GetStage aaaSettlementMainQuest'))
}
Build-Plan 0 -54995 -77896 5314 0
Build-Plan 1 -53900 -77000 5320 90
Build-Plan 2 -55800 -77900 5590 90
Build-Plan 3 -55455 -77900 5396 90
Build-Plan 4 -54700 -76500 5484 180
# Supplies for this private test: acquire a genuine guard plan, then let the mod recruit it.
Send-Game 'player.AddItem aaaSettlementStationaryGuardARING 1'|Out-Null
Build-Plan 37 -54650 -77800 5325 90
foreach($p in @(@(5,-57495,-77896),@(6,-52495,-77896),@(7,-54995,-80396),@(8,-54995,-75396))) {
 $z=Get-Native "GetTerrainHeight $($p[1]) $($p[2])"
 Build-Plan $p[0] $p[1] $p[2] ($z+5) 0
}
Build-Plan 9 -54900 -79000 5317 0
Assert-Equal (Get-Native 'GetStage aaaSettlementMainQuest') 60 'Native setup advanced to initialized settlement'
Assert-Equal (Get-Native 'aaaSettlementPlayerMenuLogic.menuenabled') 1 'Native settlement management enabled'
Assert-Equal ((Get-Native 'aaaSettlementDaysCounter.guardcount') -gt 0) $true 'Original mod registered a real guard'
Send-Game @('set aaaSettlementSuppliesStorageLogic.foodcount to 10000','save FC_Base_Native_Initialized')|Out-Null
Start-Sleep -Seconds 3
Write-Output 'Saved private initialized candidate. Duplicate fixture props and controller access still require final cleanup and validation.'
