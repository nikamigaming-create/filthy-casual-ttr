. "$PSScriptRoot\runtime-helpers.ps1"

$save = 'FC_RC16_All_In_One'
$profile = 'D:\TTWVR\MO2\profiles\TTWVR - RC16 Full Test'
$targetSave = Join-Path $profile "saves\$save.fos"

function Load-Local([string]$Name) {
    Send-XR 'input clear'
    Send-Game "load $Name" | Out-Null
    Start-Sleep -Seconds 5
    for ($i=0;$i -lt 5 -and (Get-Addon).menu;++$i) {
        Send-XR 'btn a press 165'
        Start-Sleep -Milliseconds 450
    }
    Park-Hands
    Assert-Equal (Get-Native 'GetActiveMenuMode') 0 "$Name loads in gameplay"
}

function RefID([long]$Number) { '{0:X8}' -f ($Number -band 4294967295) }
function Read-Json([string]$Name) {
    for ($i=0; $i -lt 15; ++$i) {
        try { return Get-Content -LiteralPath "$script:Session\$Name" -Raw | ConvertFrom-Json }
        catch { Start-Sleep -Milliseconds 85 }
    }
    throw "$Name did not update"
}

Send-XR @('spectator off','capture off','pace free 60','input clear','profile touch','head pose 0 1.10 0 0 -10 0','btn a press 180')
$fleet = Get-Content "$script:Repo\work\base-grounded-fleet.json" -Raw | ConvertFrom-Json
$jeep = $fleet.vehicles | Where-Object id -eq '008966'
$sedan = $fleet.vehicles | Where-Object id -eq '00D802'
if (!(Test-Path -LiteralPath $targetSave)) {
    Load-Local 'FC_Base_Grounded_Fleet'
    Assert-Equal (Get-Addon).featureMask 0x67FFFF 'All 21 supported feature flags are active'
    $x = Get-Native 'player.GetPos X'; $y = Get-Native 'player.GetPos Y'
    $saloonX = Get-Native 'ProspectorSaloonDoor.GetPos X'; $saloonY = Get-Native 'ProspectorSaloonDoor.GetPos Y'
    "Outpost ($x, $y); Prospector Saloon ($saloonX, $saloonY)"
    $robot = RefID (Get-Native 'player.PlaceAtMe NVCompanionEdE 1')
    $bench = RefID (Get-Native 'player.PlaceAtMe WorkBench 1')
    $herd = RefID (Get-Native 'player.PlaceAtMe VCrFarmBigHorner 1')
    $benchZ = Get-Native ('GetTerrainHeight ' + ($x+140) + ' ' + ($y+105))
    $herdZ = Get-Native ('GetTerrainHeight ' + ($x-290) + ' ' + ($y+150))
    Send-Game @(
        "$bench.SetPosEx $($x+140) $($y+105) $benchZ", "$bench.SetAngle Z 180",
        "$robot.MoveTo $bench 0 65 43", "$robot.SetRestrained 1", "$robot.SetAV Aggression 0",
        "$herd.SetPosEx $($x-290) $($y+150) $herdZ", "$herd.SetAngle Z 180", "$herd.SetRestrained 1",
        'set NVDLC04GenericPerkQuest.nCamaraderERank to 1', 'player.RestoreAV Health 10000',
        'player.AddItemHealthPercent Weap10mmPistol 1 .30', 'player.AddItem WeapNV9mmPistol 1 1',
        'player.AddItem 00015169 3 1', 'player.AddItem 00015198 3 1', 'player.AddItem NVRepairKit 2 1',
        'player.SetWeaponOut 0', 'set GameHour to 11', 'tmm 1'
    ) | Out-Null
    foreach ($local in '800','801','802','803','804') {
        Send-Game ('Call ({ref gear} => player.AddItem gear 1 1) (GetFormFromMod "Filthy Casual Bighorner Tack.esp" "'+$local+'")') | Out-Null
    }
    Assert-Equal ((Get-Native 'player.GetAV InventoryWeight') -lt (Get-Native 'player.GetAV CarryWeight')) $true 'Single-save equipment is under carry capacity'
    Assert-Equal (Get-Native 'player.GetDead') 0 'Player is alive at the outpost'
    for ($i=0; $i -lt 10; ++$i) {
        $mode = Get-Native 'GetActiveMenuMode'
        if ($mode -eq 0) { break }
        if ($mode -eq 1001) { Send-XR 'btn a press 175' }
        else { Send-XR 'btn b press 175' }
        Start-Sleep -Milliseconds 550
    }
    Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Gameplay is active before saving'
    @{
        save=$save; bighorner=$herd; bench=$bench; ede=$robot; arcadeJeep=$jeep.ref; arcadeSedan=$sedan.ref
        start=@($x,$y); saloon=@($saloonX,$saloonY)
    } | ConvertTo-Json | Set-Content -LiteralPath "$script:Repo\work\rc16-all-in-one.json" -Encoding utf8
    Send-Game ('save "'+$save+'"') | Out-Null
    $until = [DateTime]::UtcNow.AddSeconds(12)
    while (!(Test-Path -LiteralPath $targetSave) -and [DateTime]::UtcNow -lt $until) { Start-Sleep -Milliseconds 300 }
    Assert-Equal (Test-Path -LiteralPath $targetSave) $true 'Single test save exists in the isolated profile'
}

Load-Local $save
$manifest = Get-Content -LiteralPath "$script:Repo\work\rc16-all-in-one.json" -Raw | ConvertFrom-Json
foreach ($ref in $manifest.bighorner,$manifest.bench,$manifest.ede,$manifest.arcadeJeep,$manifest.arcadeSedan) {
    Assert-Equal (Get-Native ('IsFormValid (StringToRef "'+$ref+'")')) 1 "Reference $ref survives reloading"
}
Assert-Equal (Get-Native 'player.GetDead') 0 'Prepared save reloads alive'
Assert-Equal ((Get-Addon).book.form -gt 0) $true 'Controls book is available'

Send-Game 'coc GSProspectorSaloonInterior' | Out-Null
Start-Sleep -Seconds 3
$eq = Read-Json 'pool-equipment.json'
Assert-Equal @($eq.items | Where-Object valid).Count 24 'The same save enters the saloon with all Pool gear'
Assert-Equal ((Get-Native '(GetFormFromMod "Filthy Casual Pool Equipment.esp" "000917")') -gt 0) $true 'Chalkboard is present from the same save'

Load-Local $save
$driveFile = "$script:Session\arcade-drive.json"
$stateFile = "$script:Session\vehicle-state.json"
Remove-Item -LiteralPath $driveFile,$stateFile -ErrorAction SilentlyContinue
$target = '(StringToRef "'+$jeep.ref+'")'
Send-Game ('Call ({ref jeep} => player.MoveTo jeep 0 115 0) '+$target) | Out-Null
Start-Sleep -Seconds 1
Send-Game ('Call ({ref jeep} => jeep.Activate player 1) '+$target) | Out-Null
Start-Sleep -Seconds 4
$w = Read-Json 'vehicle-state.json'
Assert-Equal $w.arcadeHandling 1 'Fitted Jeep acquires arcade handling'
Assert-Equal ((Read-Json 'arcade-drive.json').wheelHits -ge 2) $true 'Jeep sees road support under its wheels'
$p0 = $w.position
Send-XR @('trigger r 1','stick l .18 0')
Start-Sleep -Seconds 3
$w = Read-Json 'vehicle-state.json'
$speed = (Read-Json 'arcade-drive.json').speedMps
$travel = [Math]::Sqrt([Math]::Pow($w.position[0]-$p0[0],2)+[Math]::Pow($w.position[1]-$p0[1],2))
Assert-Equal ($speed -gt 3 -and $travel -gt 60) $true "Trigger moves the Jeep through native collision (speed $speed, travel $travel)"
Send-XR @('trigger r 0','stick l 0 0','trigger l 1')
Start-Sleep -Seconds 2
Assert-Equal ((Read-Json 'arcade-drive.json').speedMps -lt $speed) $true 'Left trigger slows the car'
Send-XR @('trigger l 0','btn b press 200')
Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).seatContext 0 'Exit returns to on-foot controls'
