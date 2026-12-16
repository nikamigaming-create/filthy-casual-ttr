. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -5 0','btn a press 150')
Send-Game @('load FC_Base_Fleet_Ready')|Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 140');Start-Sleep -Milliseconds 500}
Park-Hands
Assert-Equal (Get-Native 'MenuMode') 0 'Loaded courtyard for layout pass'
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0')|Out-Null
Assert-Equal ((Get-Native 'CompileScript "FCBaseSafety.txt"') -ne 0) $true 'Test-base wildlife filter compiles'
Write-Output ('Local ants cleared from this test save: '+(Get-Native 'Call (CompileScript "FCBaseSafety.txt")'))
$m=Get-Content "$script:Repo\work\base-fleet-ready.json" -Raw|ConvertFrom-Json
function Place-Ref([string]$ref,[double]$x,[double]$y,[double]$z,[double]$yaw){
 Assert-Equal (Get-Native ('Call (CompileScript "FCReadyPlace.txt") '+$ref+" ($x) ($y) ($z) ($yaw)")) 1 'Native reference placed'
}
function Ref([string]$hex){'(StringToRef "'+$hex+'")'}
# Layout uses measured mesh floors, not scene-node origins. Keep a central pedestrian court.
$layout=@(
 @('aaaSettlementShackA',-55800,-77900,276,270),
 @('aaaSettlementShackB',-56000,-76600,-2,270),
 @('aaaSettlementBarracks',-54700,-76500,162,180),
 @('aaaSettlementMarket',-54900,-79000,0,0),
 @('aaaSettlementGuardTower',-57200,-75600,450,90),
 @('aaaWFWorkbench',-54000,-78100,17.5,90),
 @('aaaWFPropClassicStreetDomeLampOn',-53780,-78000,0,0)
)
$floors=@{}
foreach($v in $layout){
 $item=$m.buildings|Where-Object base -eq $v[0]
 $g=Get-Native ("GetTerrainHeight "+$v[1]+' '+$v[2]);$z=$g+$v[3]+2
 Place-Ref (Ref $item.ref) $v[1] $v[2] $z $v[4]
 $item.x=$v[1];$item.y=$v[2];$item.z=$z
 $item|Add-Member -NotePropertyName yaw -NotePropertyValue $v[4] -Force
 $floors[$v[0]]=$g+2
}
# Storage front faces the same court as the bench, with space between each locker.
$i=0
foreach($item in $m.storage){
 $x=-54000;$y=-77800+$i*160;$g=Get-Native "GetTerrainHeight $x $y"
 Place-Ref (Ref $item.ref) $x $y ($g+2) 90
 $item.x=$x;$item.y=$y;$item.z=$g+2;$i++
}
# Sleeping corner inside the west house, clear center aisle and clear door.
$furniture=@()
foreach($v in @(@('Bedroll A','001347C9',-56020,-78050,0),@('Bedroll B','001347CA',-56020,-77750,180),@('Personal locker','0009874E',-55950,-78130,90))){
 $n=Get-Native ('player.PlaceAtMe '+$v[1]+' 1');$hex=('{0:X8}' -f $n)
 Assert-Equal ($n -ne 0) $true ('Native furniture: '+$v[0])
 Place-Ref (Ref $hex) $v[2] $v[3] ($floors.aaaSettlementShackA+3) $v[4]
 $furniture+=@{name=$v[0];ref=$hex;x=$v[2];y=$v[3];z=$floors.aaaSettlementShackA+3}
}
$m|Add-Member -NotePropertyName furnishings -NotePropertyValue $furniture -Force
# Guards stand clear of entrances and the storage aisle.
$positions=@(@(-55100,-78400),@(-54400,-77100),@(-53800,-78600))
for($i=0;$i -lt $m.troops.Count;$i++){
 $t=$m.troops[$i];$x=$positions[$i][0];$y=$positions[$i][1];$z=(Get-Native "GetTerrainHeight $x $y")+10
 Place-Ref (Ref $t.ref) $x $y $z 180;$t.x=$x;$t.y=$y;$t.z=$z
}
$z=Get-Native 'GetTerrainHeight -53200 -75200'
Place-Ref '(GetFormFromMod "Player Vertibird.esm" "000E05")' -53200 -75200 ($z-40) 0
$m.aircraft.x=-53200;$m.aircraft.y=-75200;$m.aircraft.z=$z-40
$g=Get-Native 'GetTerrainHeight -54500 -78350'
Send-Game @('player.SetPos X -54500','player.SetPos Y -78350',('player.SetPos Z '+($g+10)),'player.SetGhost 0')|Out-Null
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'MenuMode') 0 'Courtyard is playable before save'
Send-Game @('save FC_Base_Fleet_Ready')|Out-Null
Start-Sleep -Seconds 3
$m|ConvertTo-Json -Depth 9|Set-Content "$script:Repo\work\base-fleet-ready.json"
Send-XR @('head pose 0 1.1 0 180 -8 0');Start-Sleep -Seconds 1
Save-Eyes 'base-layout-workshop'|Out-Host
Send-XR @('head pose 0 1.1 0 0 -3 0');Start-Sleep -Seconds 1
Save-Eyes 'base-layout-courtyard'|Out-Host
Send-Game @('player.SetGhost 1','player.SetPos X -55800','player.SetPos Y -77900',('player.SetPos Z '+($floors.aaaSettlementShackA+10)))|Out-Null
Start-Sleep -Seconds 2
Send-XR @('head pose 0 1.1 0 0 -8 0');Start-Sleep -Seconds 1
Save-Eyes 'base-layout-sleeping'|Out-Host
Write-Output 'Layout saved; views are inspection only and not resaved.'
