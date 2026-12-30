. "$PSScriptRoot\runtime-helpers.ps1"

function Resume-Gameplay([string]$Save){
    Send-Game "load $Save" | Out-Null
    Start-Sleep -Seconds 7
    for ($i=0; $i -lt 5 -and (Get-Addon).menu; ++$i) {
        Send-XR 'btn a press 170'
        Start-Sleep -Milliseconds 350
    }
    Park-Hands
    Assert-Equal (Get-Native 'MenuMode') 0 "Gameplay active after loading $Save"
}

Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -10 0','btn a press 180')
$save='FC_All_Cars_RC12'
if ($env:FC_FLEET_RELOAD_ONLY -ne '1') {
    Resume-Gameplay 'SC_QA_scope_autosave'
    # The open lot east of the older road test has room for five rows and
    # keeps the parking spots away from the road mesh seam.
    $x=-52200
    $y=-80050
    $startY=$y-650
    $z=Get-Native "GetTerrainHeight $x $startY"
    Send-Game @('player.SetWeaponOut 0','set GameHour to 12','player.RestoreAV Health 10000',
               "player.SetPos X $x","player.SetPos Y $startY",("player.SetPos Z "+($z+16)),'player.SetAngle Z 0') | Out-Null
    Start-Sleep -Seconds 6
    Assert-Equal (Get-Native 'player.GetDead') 0 'Fleet test character is alive'

    $source=Get-Content -LiteralPath "$script:Repo\work\fleet-ready-catalog.json" -Raw | ConvertFrom-Json
    $models=[regex]::Matches((Get-Content -LiteralPath "$script:Repo\vehicle-vr\fleet_catalog.hpp" -Raw),'\{"([0-9A-F]{6})","([^"]+)"')
    $cars=[Collections.Generic.List[object]]::new()
    Assert-Equal $models.Count 25 'The fixture covers all supported car and utility models'
    Assert-Equal ((Get-Native 'CompileScript "FCReleaseParkCar.txt"') -ne 0) $true 'Native parking and fueling fixture compiles'
    for ($i=0; $i -lt $models.Count; ++$i) {
        $id=$models[$i].Groups[1].Value
        $name=$models[$i].Groups[2].Value
        $info=$source | Where-Object id -eq $id
        if (!$info) { throw "Missing donor fuel and equipment data for $name" }
        $px=$x+(($i%5)-2)*350
        $py=$y+375+[math]::Floor($i/5)*490
        $pz=Get-Native "GetTerrainHeight $px $py"
        $call='Call (CompileScript "FCReleaseParkCar.txt") (GetFormFromMod "UmDrivingVIIIb.esp" "{0}") ({1}) ({2}) ({3}) {4} {5} {6}' -f $id,$px,$py,$pz,$info.tank,$info.MaxAmmoA,$info.MaxAmmoB
        $ref=Get-Native $call
        Assert-Equal ($ref -ne 0) $true ("Parked and fueled $name")
        $cars.Add([ordered]@{name=$name;base=$id;ref=('{0:X8}' -f ([long]$ref -band 4294967295));x=$px;y=$py;z=$pz})
    }
    $cars | ConvertTo-Json -Depth 3 | Set-Content -LiteralPath "$script:Repo\work\rc12-all-cars.json"
    Send-Game "save $save" | Out-Null
    Start-Sleep -Seconds 2
}

Resume-Gameplay $save
$cars=Get-Content -LiteralPath "$script:Repo\work\rc12-all-cars.json" -Raw | ConvertFrom-Json
foreach ($car in $cars) {
    Assert-Equal (Get-Native ('IsFormValid (StringToRef "'+$car.ref+'")')) 1 ("$($car.name) survives save and reload")
}
Assert-Equal ((Get-Native 'player.GetAV InventoryWeight') -lt (Get-Native 'player.GetAV CarryWeight')) $true 'Fleet save reloads unencumbered'
Send-XR 'head to 0 1.1 0 0 -8 0 650'
Start-Sleep -Milliseconds 800
Save-Eyes 'rc12-fleet-loaded' | Out-Host
Send-XR 'spectator pose 0 9 8 0 -33 0'
Start-Sleep -Seconds 1
Save-Eyes 'rc12-fleet-overview' | Out-Host
Send-XR 'spectator off'
