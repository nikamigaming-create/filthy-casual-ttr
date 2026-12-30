. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 180')
Send-Game @('load FC_RobCo_Fort_Showcase')|Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 140');Start-Sleep -Milliseconds 500}
Park-Hands
foreach($udf in @('FCReadyPlace.txt','FCReadyStock.txt','FCReadyPack.txt','FCReadyCar.txt')){Assert-Equal ((Get-Native ('CompileScript "'+$udf+'"')) -ne 0) $true ('Fixture function compiles: '+$udf)}
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 12','player.RestoreAV Health 10000','player.SetAV RadiationRads 0')|Out-Null
function Ref([long]$n){'(StringToRef "'+('{0:X8}' -f ($n -band 4294967295))+'")'}
function Ready-Save([string]$name){
 for($i=0;$i -lt 10;$i++){
  if((Get-Native 'MenuMode 1001') -eq 1){Send-Game @('CloseActiveMenu')|Out-Null;Start-Sleep -Milliseconds 400}else{break}
 }
 Assert-Equal (Get-Native 'MenuMode') 0 'Gameplay active before saving'
 Send-Game @('save '+$name)|Out-Null
 Start-Sleep -Seconds 3
 $save='D:\TTWVR\MO2\profiles\TTWVR - Addon QA\saves\'+$name+'.fos'
 Assert-Equal (Test-Path -LiteralPath $save) $true ('Save file actually written: '+$name)
}
function Stock([string]$owner,[string]$item,[int]$n){
 if($item -match '^[0-9A-Fa-f]{8}$'){$item='(StringToRef "'+$item+'")'}
 $r=Get-Native ('Call (CompileScript "FCReadyStock.txt") '+$owner+' '+$item+' '+$n)
 Assert-Equal $r $n ("Stock $owner / $item")
}
function Place([string]$owner,[double]$x,[double]$y,[double]$dz=0,[double]$yaw=0){
 $z=(Get-Native ("GetTerrainHeight $x $y"))+$dz
 Assert-Equal (Get-Native ('Call (CompileScript "FCReadyPlace.txt") '+$owner+" ($x) ($y) ($z) ($yaw)")) 1 'Place fixture on measured terrain'
 return $z
}
$manifest=[ordered]@{save='FC_Base_Fleet_Ready';graphics='All five graphics mods enabled';buildings=@();vehicles=@();troops=@();storage=@()}
# Preserve actual native-built references and their scripts. Correct tilted/sunken preview transforms.
$original=Get-Content "$script:Repo\work\base-ready-probe.json" -Raw|ConvertFrom-Json
foreach($p in $original.objects){
 if($p.ref -eq '00000000' -or $p.base -eq 'aaaSettlementWaterWell'){continue}
 $owner='(StringToRef "'+$p.ref+'")'
 $z=Place $owner $p.position[0] $p.position[1] 1 0
 $manifest.buildings+=@{base=$p.base;ref=$p.ref;x=$p.position[0];y=$p.position[1];z=$z[-1]}
}
# Footlockers are the game's empty container. Contents remain native persistent inventory.
$boxes=@{}
$bi=0
foreach($label in @('Equipment','Fuel and repairs','Ammunition','Food and drinks')){
 $n=Get-Native 'player.PlaceAtMe 0009874E 1'
 Assert-Equal ($n -ne 0) $true ('Create '+$label+' footlocker')
 $owner=Ref $n;$boxes[$label]=$owner
 $z=Place $owner (-54600+$bi*130) -78400 2 0
 $manifest.storage+=@{contents=$label;ref=('{0:X8}' -f $n);x=(-54600+$bi*130);y=-78400;z=$z[-1]}
 $bi++
}
$mats=@('SpareParts','TMMiscWood','aaaWFStone','TMMiscCloth','TMMiscGlass','ScrapElectronics','aaaWFBones','BodyPart03')
foreach($m in $mats){Stock 'aaaWFFortSuppliesRef' $m 10000;Stock 'player' $m 0}
Assert-Equal (Get-Native 'Call aaaWFBenchCountFN SpareParts') 10000 'Original builder sees stored supplies without carrying them'
$moved=Get-Native ('Call (CompileScript "FCReadyPack.txt") '+$boxes.Equipment)
Write-Output "Moved $moved nonquest unequipped inventory items to equipment locker"
Stock $boxes.'Fuel and repairs' '(GetFormFromMod "UmDrivingVIIIb.esp" "000AE1")' 200
Stock $boxes.'Fuel and repairs' '(GetFormFromMod "UmDrivingVIIIb.esp" "0066EB")' 100
Stock $boxes.'Fuel and repairs' '(GetFormFromMod "UmDrivingVIIIb.esp" "000AE3")' 2
foreach($item in @('AmmoElectronChargePack','Ammo5mm','Ammo127mm','Ammo25mmGrenade','AmmoMissile','AmmoFatMans','Ammo10mm','Ammo556mm')){Stock $boxes.Ammunition $item 10000}
$forms=Get-Content "$script:Repo\work\vehicle-controls\bottle-forms.json" -Raw|ConvertFrom-Json
foreach($item in @($forms|Where-Object {$_.type -eq 'ALCH' -and $_.MODL -match 'liquorbottles|sodabottleclosed|ssbottle01'})){Stock $boxes.'Food and drinks' $item.id 25}
Stock $boxes.'Food and drinks' '00015169' 100
Stock $boxes.'Food and drinks' 'WaterPurified' 250
Send-Game @('set aaaSettlementSuppliesStorageLogic.foodcount to 10000')|Out-Null
# The original ammo crate converts inventory into these six saved reserves.
# Its interior is unloaded here: initialize the same reserves directly for this test save.
foreach($item in @('AmmoElectronChargePack','Ammo5mm','Ammo127mm','Ammo25mmGrenade','AmmoMissile','AmmoFatMans')){Stock 'PVHAmmoCrateREF' $item 0}
Send-Game @('set PVHAmmoCrateREF.iWaiting to 0','set PVHGeneralQuest.VertibirdHealth to 750','set PVHAmmoCrateREF.fECP to 10000','set PVHAmmoCrateREF.f5mm to 10000','set PVHAmmoCrateREF.f127mm to 10000','set PVHAmmoCrateREF.f25mm to 10000','set PVHAmmoCrateREF.fMissiles to 10000','set PVHAmmoCrateREF.fMiniNukes to 10000')|Out-Null
foreach($v in @('fECP','f5mm','f127mm','f25mm','fMissiles','fMiniNukes')){Assert-Equal ((Get-Native ('PVHAmmoCrateREF.'+$v)) -ge 10000) $true ('Vertibird loaded: '+$v)}
# Native landed aircraft: clear pad north of buildings, not inside the fleet.
$bird='(GetFormFromMod "Player Vertibird.esm" "000E05")'
$birdZ=Place $bird -54000 -76000 -40 0
$manifest.aircraft=@{x=-54000;y=-76000;z=$birdZ[-1];ammoEach=10000;health=750}
$manifest|ConvertTo-Json -Depth 8|Set-Content "$script:Repo\work\base-stock-draft.json"
Ready-Save 'FC_Base_Stock_Draft'
$fleet=Get-Content "$script:Repo\work\fleet-ready-catalog.json" -Raw|ConvertFrom-Json
$index=0
foreach($f in $fleet){
 $base='(GetFormFromMod "UmDrivingVIIIb.esp" "'+$f.id+'")'
 $n=Get-Native ('player.PlaceAtMe '+$base+' 1')
 Assert-Equal ($n -ne 0) $true ('Create '+$f.name+' / '+$f.edid)
 $owner=Ref $n
 # Two banks, with a broad central lane. The Roadster is in the nearest slot.
 $col=$index%7;$row=[math]::Floor($index/7)
 $x=-53000+$col*650;$y=-80000+$row*950
 $z=Place $owner $x $y 80 0
 Stock $owner '(GetFormFromMod "UmDrivingVIIIb.esp" "000AE0")' $f.tank
 if($f.MaxAmmoA){Stock $owner '(GetFormFromMod "UmDrivingVIIIb.esp" "016C7C")' $f.MaxAmmoA}
 if($f.MaxAmmoB){Stock $owner '(GetFormFromMod "UmDrivingVIIIb.esp" "016C7D")' $f.MaxAmmoB}
 $health=Get-Native ('Call (CompileScript "FCReadyCar.txt") '+$owner+' '+$f.tank+' '+$f.MaxAmmoA+' '+$f.MaxAmmoB)
 Assert-Equal ($health -gt 0) $true ('Vehicle repaired: '+$f.name)
 $manifest.vehicles+=@{name=$f.name;model=$f.model;id=$f.id;ref=('{0:X8}' -f $n);fuel=$f.tank;ammoA=$f.MaxAmmoA;ammoB=$f.MaxAmmoB;x=$x;y=$y;z=$z[-1]}
 $index++
}
# The existing three original Enclave Commander soldiers keep registration and AI.
$i=0
foreach($hex in @('FF002DB3','FF002DB4','FF002DB5')){
 $owner='(StringToRef "'+$hex+'")'
 Assert-Equal (Get-Native ('IsFormValid '+$owner)) 1 'Original commandable soldier exists'
 $z=Place $owner (-55200+$i*150) -78800 12 180
 $manifest.troops+=@{ref=$hex;x=(-55200+$i*150);y=-78800;z=$z[-1]};$i++
}
Send-Game @('set J3XAlphaSquadGlobalCommand to 1')|Out-Null
Stock 'player' '0000434F' 1
Stock 'player' '0008F21E' 1
Stock 'player' '00004241' 120
Stock 'player' '0006B53D' 240
Stock 'player' '00015169' 5
Stock 'player' 'WaterPurified' 1
$weight=Get-Native 'player.GetAV InventoryWeight';$capacity=Get-Native 'player.GetAV CarryWeight'
Assert-Equal ($weight -lt $capacity) $true "Unencumbered: $weight / $capacity"
$manifest.weight=$weight;$manifest.capacity=$capacity
$z=Get-Native 'GetTerrainHeight -54200 -78800'
Send-Game @('player.SetPos X -54200','player.SetPos Y -78800',('player.SetPos Z '+($z+10)),'player.SetAngle Z 290','player.SetGhost 0')|Out-Null
Ready-Save 'FC_Base_Fleet_Ready'
$manifest|ConvertTo-Json -Depth 8|Set-Content "$script:Repo\work\base-fleet-ready.json"
Save-Eyes 'base-fleet-ready'|Out-Host
Write-Output 'Fixture saved; persistence and visual acceptance follow separately.'
