. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 180')
Send-Game @('load FC_Base_Stock_Draft')|Out-Null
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
$loaded=Get-Content "$script:Repo\work\base-stock-draft.json" -Raw|ConvertFrom-Json
$manifest=[ordered]@{};foreach($property in $loaded.PSObject.Properties){$manifest[$property.Name]=$property.Value}
$fleet=Get-Content "$script:Repo\work\fleet-ready-catalog.json" -Raw|ConvertFrom-Json
$fleet=@($fleet|Where-Object {$_.model -notmatch 'Motorcycle'})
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
