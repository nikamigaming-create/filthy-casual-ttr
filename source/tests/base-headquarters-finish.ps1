. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -5 0','btn a press 150')
Send-Game @('load FC_Base_Fleet_Ready')|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 140');Start-Sleep -Milliseconds 500}
Park-Hands
Send-Game @('player.SetGhost 1')|Out-Null
$m=Get-Content "$script:Repo\work\base-fleet-ready.json" -Raw|ConvertFrom-Json
function Ref([string]$hex){'(StringToRef "'+$hex+'")'}
function Put([string]$r,[double]$x,[double]$y,[double]$z,[double]$yaw){Assert-Equal (Get-Native ('Call (CompileScript "FCReadyPlace.txt") '+$r+" ($x) ($y) ($z) ($yaw)")) 1 'Placed original headquarters component'}
$old=$m.buildings|Where-Object base -eq 'aaaSettlementShackA'
$floor=Get-Native 'GetTerrainHeight -55800 -77900'
$house=Get-Native 'player.PlaceAtMe aaaSettlementPlayerHome 1';$hh=('{0:X8}' -f $house)
Assert-Equal ($house -ne 0) $true 'Original headquarters created'
Put (Ref $hh) -55800 -77900 ($floor+278) 90
Get-Native ('Call (CompileScript "FCReadyDisable.txt") '+(Ref $old.ref))|Out-Null
$old.base='aaaSettlementPlayerHome';$old.ref=$hh;$old.x=-55800;$old.y=-77900;$old.z=$floor+278;$old.yaw=90
foreach($f in $m.furnishings){Get-Native ('Call (CompileScript "FCReadyDisable.txt") '+(Ref $f.ref))|Out-Null}
$m.furnishings=@()
$door=Get-Native 'player.PlaceAtMe aaaSettlementPlayerHomeOutDoor 1';$dh=('{0:X8}' -f $door)
Put (Ref $dh) -55475 -77900 ($floor+2) 90
$m|Add-Member -NotePropertyName headquartersDoor -NotePropertyValue @{ref=$dh;x=-55475;y=-77900;z=$floor+2;yaw=90} -Force
$sup=Get-Native 'player.PlaceAtMe aaaSettlementSuppliesStorage 1';$sh=('{0:X8}' -f $sup)
$sg=Get-Native 'GetTerrainHeight -53900 -77000'
Put (Ref $sh) -53900 -77000 ($sg+2) 90
$m.buildings+=@{base='aaaSettlementSuppliesStorage';ref=$sh;x=-53900;y=-77000;z=$sg+2;yaw=90}
Send-Game @('set aaaSettlementMainQuest.FortHQPlaced to 1','set aaaSettlementMainQuest.FortHQDoorPlaced to 1','set aaaSettlementMainQuest.SuppliesStoragePlaced to 1')|Out-Null
Send-Game @('player.SetPos X -55260','player.SetPos Y -77900',('player.SetPos Z '+($floor+10)))|Out-Null
Send-XR @('head pose 0 1.1 0 0 -5 0');Start-Sleep -Seconds 2
Save-Eyes 'headquarters-door-fit'|Out-Host
$outside=Get-Native 'player.GetParentCell'
Get-Native ('Call (CompileScript "FCReadyActivate.txt") '+(Ref $dh))|Out-Null;Start-Sleep -Seconds 5
Assert-Equal ((Get-Native 'player.GetParentCell') -ne $outside) $true 'Original headquarters door enters its own interior'
Save-Eyes 'headquarters-interior'|Out-Host
$exit=Get-Native 'Call (CompileScript "FCSettlementFind.txt") aaaSettlementPlayerHomeInDoor'
Assert-Equal ($exit -ne 0) $true 'Original return door present inside headquarters'
Get-Native ('Call (CompileScript "FCReadyActivate.txt") '+(Ref ('{0:X8}' -f $exit)))|Out-Null;Start-Sleep -Seconds 5
Assert-Equal (Get-Native 'player.GetParentCell') $outside 'Original interior door returns to the base'
$g=Get-Native 'GetTerrainHeight -54500 -78350'
Send-Game @('player.SetPos X -54500','player.SetPos Y -78350',('player.SetPos Z '+($g+10)),'player.SetGhost 0')|Out-Null
for($i=0;$i -lt 6 -and (Get-Native 'MenuMode 1001') -eq 1;$i++){Send-Game @('CloseActiveMenu')|Out-Null;Start-Sleep -Milliseconds 300}
Assert-Equal (Get-Native 'MenuMode') 0 'Base ready to save after doorway check'
Send-Game @('save FC_Base_Fleet_Ready')|Out-Null;Start-Sleep -Seconds 3
$m|ConvertTo-Json -Depth 9|Set-Content "$script:Repo\work\base-fleet-ready.json"
Write-Output 'PASS: original headquarters, linked interior/return, supplies storage, and coherent exterior saved.'
