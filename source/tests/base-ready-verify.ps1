. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 180')
Send-Game @('load FC_Base_Fleet_Ready')|Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 140');Start-Sleep -Milliseconds 500}
Park-Hands
$manifest=Get-Content "$script:Repo\work\base-fleet-ready.json" -Raw|ConvertFrom-Json
function Read([string]$hex,[int]$mode,[string]$item='Player') {Get-Native ('Call (CompileScript "FCReadyRead.txt") (StringToRef "'+$hex+'") '+$mode+' '+$item)}
Assert-Equal (Get-Native 'player.GetDead') 0 'Player alive after fresh-process load'
$w=Get-Native 'player.GetAV InventoryWeight';$c=Get-Native 'player.GetAV CarryWeight'
Assert-Equal ($w -lt $c) $true "Ready without encumbrance ($w / $c)"
Assert-Equal ((Get-Native 'Call aaaWFBenchCountFN SpareParts') -ge 10000) $true '10,000 shared building parts persist and are visible to original builder'
foreach($v in @('fECP','f5mm','f127mm','f25mm','fMissiles','fMiniNukes')){Assert-Equal ((Get-Native ('PVHAmmoCrateREF.'+$v)) -ge 10000) $true ('Onboard ammo persists: '+$v)}
Assert-Equal ((Get-Native 'PVHGeneralQuest.VertibirdHealth') -ge 749) $true 'Aircraft fully repaired after reload'
foreach($car in $manifest.vehicles){
 Assert-Equal (Read $car.ref 0 '(GetFormFromMod "UmDrivingVIIIb.esp" "000AE0")') $car.fuel ('Saved full fuel: '+$car.name)
 Assert-Equal ((Read $car.ref 4) -gt 0) $true ('Saved vehicle alive: '+$car.name)
 if($car.ammoA){Assert-Equal (Read $car.ref 0 '(GetFormFromMod "UmDrivingVIIIb.esp" "016C7C")') $car.ammoA ('Loaded primary: '+$car.name)}
 if($car.ammoB){Assert-Equal (Read $car.ref 0 '(GetFormFromMod "UmDrivingVIIIb.esp" "016C7D")') $car.ammoB ('Loaded secondary: '+$car.name)}
}
foreach($building in $manifest.buildings){Assert-Equal (Read $building.ref 5) 0 ('Constructed building enabled: '+$building.base)}
foreach($troop in $manifest.troops){Assert-Equal (Read $troop.ref 6) 0 'Original soldier alive and package evaluated'}
Assert-Equal (Get-Native 'J3XAlphaSquadGlobalCommand') 1 'Original guard order persists'
$fuel=$manifest.storage|Where-Object contents -eq 'Fuel and repairs'
Assert-Equal (Read $fuel.ref 0 '(GetFormFromMod "UmDrivingVIIIb.esp" "000AE1")') 200 '200 reserve fuel cans in locker'
Assert-Equal (Read $fuel.ref 0 '(GetFormFromMod "UmDrivingVIIIb.esp" "0066EB")') 100 '100 repair supplies in locker'
Save-Eyes 'base-ready-reloaded'|Out-Host
# Separate views are inspection positions only; do not save these moves.
foreach($view in @(@('fleet',-53350,-80900,35),@('base',-53600,-79250,305),@('aircraft',-54000,-77250,0))){
 $z=Get-Native ("GetTerrainHeight "+$view[1]+' '+$view[2])
 Send-Game @('player.SetGhost 1',('player.SetPos X '+$view[1]),('player.SetPos Y '+$view[2]),('player.SetPos Z '+($z+10)),('player.SetAngle Z '+$view[3]))|Out-Null
 Start-Sleep -Seconds 2
 Save-Eyes ('base-ready-'+$view[0])|Out-Host
}
Write-Output 'PASS: fresh process preserves base, fleet fuel/ammunition, aircraft supplies, guard order, reserve lockers, and unencumbered player.'
