. "$PSScriptRoot\runtime-helpers.ps1"

function Resume-Save([string]$Name) {
    Send-XR @('input clear','head pose 0 1.1 0 0 -10 0','btn a press 160')
    Send-Game "load $Name" | Out-Null
    Start-Sleep -Seconds 6
    for ($i=0; $i -lt 4 -and (Get-Addon).menu; ++$i) {
        Send-XR 'btn a press 160'
        Start-Sleep -Milliseconds 420
    }
    Park-Hands
    Assert-Equal (Get-Native 'MenuMode') 0 "Save $Name loads normally"
}
function Load-Fleet { Resume-Save 'FC_All_Cars_RC12' }
function Wait-Input { Start-Sleep -Milliseconds 300 }
function Press-A { Send-XR 'btn a press 150'; Wait-Input }
function Press-B { Send-XR 'btn b press 150'; Wait-Input }
function Down {
    Send-XR 'stick r 0 -1'
    Start-Sleep -Milliseconds 100
    Send-XR 'stick r 0 0'
    Wait-Input
}
function Step-Height([int]$Sign) {
    Send-XR "stick r $Sign 0"
    Start-Sleep -Milliseconds 120
    Send-XR 'stick r 0 0'
    Wait-Input
}
function Open-Height([int]$Mode) {
    Assert-Equal (Get-Addon).seatContext $Mode 'Height context matches the native seat'
    Send-Game 'sc_settings' | Out-Null
    Wait-Input
    Press-A
    Assert-Equal (Get-Addon).settingsPage 1 'Height page is reachable from settings'
}
function Close-Height { Press-B; Press-B; Assert-Equal (Get-Addon).heightMenu $false 'Save and close exits settings' }
function Near([double]$Actual,[double]$Expected,[string]$Claim) {
    Assert-Equal ([Math]::Abs($Actual-$Expected) -lt .004) $true $Claim
}
function Wheel { Get-Content "$script:Session\vehicle-state.json" -Raw | ConvertFrom-Json }
function Move-Rim([double]$Degrees,[switch]$LeftOnly) {
    $w=Wheel
    $theta=$Degrees*[Math]::PI/180
    for ($hand=0; $hand -lt 2; ++$hand) {
        if ($LeftOnly -and $hand -eq 1) { break }
        $sign=if($hand){1}else{-1}
        $side=if($hand){'r'}else{'l'}
        $state=Get-Content "$script:Session\state.json" -Raw | ConvertFrom-Json
        $pose=if($hand){$state.handR.pos}else{$state.handL.pos}
        $target=for($axis=0;$axis -lt 3;++$axis){
            $w.center[$axis]+$sign*([Math]::Cos($theta)*($w.right[$axis]-$w.center[$axis])+[Math]::Sin($theta)*($w.up[$axis]-$w.center[$axis]))
        }
        $point=for($axis=0;$axis -lt 3;++$axis){$pose[$axis]+$target[$axis]-$w.palms[$hand][$axis]}
        Send-XR ('hand {0} to grip {1:F4} {2:F4} {3:F4} {4:F4} 12 0 520' -f $side,$point[0],$point[1],$point[2],$script:wheelYaw)
    }
    Start-Sleep -Milliseconds 760
}

Send-XR @('capture off','pace free 60','profile touch')
$readOnly=$env:RC13_SEAT_RELOAD -eq '1'
if($env:RC13_FLIGHT_ONLY -ne '1') {
Load-Fleet
if (!$readOnly) {
    Open-Height 0
    $original=(Get-Addon).heightOffset
    Step-Height 1
    Near (Get-Addon).heightOffset ($original+.01) 'Ground height can move up one centimeter'
    Step-Height -1
    Near (Get-Addon).heightOffset $original 'Ground height can move back down'
    Down
    Press-A
    Near (Get-Addon).heightOffset .55 'Stable tracked 1.10m head measures the 1.65m target'
    Send-XR 'head height 0.1'
    Wait-Input
    Press-A
    Near (Get-Addon).heightOffset .55 'Bad head height cannot overwrite a saved seat'
    Send-XR 'head height 1.1'
    Start-Sleep -Milliseconds 550
    Press-A
    Near (Get-Addon).heightOffset .55 'Recovery and repeating calibration preserve the same result'
    Close-Height
    Load-Fleet
}
Near (Get-Addon).heightOffset .55 'Ground height persists after reopening the save'

$fleet=Get-Content -LiteralPath "$script:Repo\work\rc12-all-cars.json" -Raw | ConvertFrom-Json
$roadster=$fleet | Where-Object base -eq '00E6BC'
$ref=[Convert]::ToInt32($roadster.ref,16)
$board='Call (CompileScript "FCVehicleTest.txt") "'+$roadster.ref+'" 1'
Get-Native $board | Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).seatContext 1 'Native Roadster driver seat opens from the saved lot'
Assert-Equal (Wheel).active $true 'Roadster driver steering is active'
Assert-Equal (Wheel).car ([uint32]([long]$ref -band 4294967295)) 'Driving is bound to the boarded Roadster'
Assert-Equal (Wheel).arcadeHandling 0 'Grip steering is tested with native handling'

if (!$readOnly) {
    Open-Height 1
    $original=(Get-Addon).heightOffset
    Step-Height 1
    Step-Height 1
    Step-Height -1
    Near (Get-Addon).heightOffset ($original+.01) 'Car height can move up and down'
    Down
    Press-A
    Near (Get-Addon).heightOffset ($original+.01) 'Ground calibration cannot reset the car seat'
    Close-Height
}
Near (Get-Addon).heightOffset .01 'Roadster seat restores its own height'
if (!$readOnly) {
    $w=Wheel
    $script:wheelYaw=[Math]::Atan2(-$w.center[0],-$w.center[2])*180/[Math]::PI
    Send-XR ('head to 0 1.1 0 {0:F4} -26 0 700' -f $script:wheelYaw)
    Start-Sleep -Milliseconds 820
    Move-Rim 0
    Move-Rim 0
    Send-XR @('grip l .9','grip r .9')
    Start-Sleep -Milliseconds 600
    $grip=Wheel
    Assert-Equal ($grip.grabbed[0] -eq 1 -and $grip.grabbed[1] -eq 1) $true 'Both hands grab the driver wheel'
    Save-Eyes 'rc13-driver-grip' | Out-Host
    Move-Rim 37
    Assert-Equal ([Math]::Abs((Wheel).steer) -gt .19) $true 'Turning the held wheel steers without arcade handling'
    Save-Eyes 'rc13-driver-turn' | Out-Host
}
Send-XR @('grip l 0','grip r 0','btn b press 180')
Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).seatContext 0 'Native vehicle exit restores the ground seat'
Near (Get-Addon).heightOffset .55 'Leaving driving restores independent ground offset'
Get-Native $board | Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).seatContext 1 'Re-entering restores the driver context'
Near (Get-Addon).heightOffset .01 'Re-entering restores car height without rewriting ground'
Send-XR 'btn b press 180'
Start-Sleep -Seconds 2
}

if($env:RC13_TEST_FLIGHT -eq '1') {
    Resume-Save 'FC_Vehicles_Stocked'
    Assert-Equal (Get-Native 'PVHVertibirdREF.GetDisabled') 0 'Stocked save has a landed aircraft'
    Send-Game 'PVHVertibirdREF.Activate player 1' | Out-Null
    Start-Sleep -Milliseconds 600
    Press-A
    $end=[DateTime]::UtcNow.AddSeconds(8)
    do {
        Start-Sleep -Milliseconds 300
        $boarded=Get-Native 'player.GetInCell PVHVertibirdInteriorCell'
    } until($boarded -eq 1 -or [DateTime]::UtcNow -gt $end)
    Assert-Equal $boarded 1 'Native aircraft boarding enters the cabin'
    $activated=[DateTime]::UtcNow
    Get-Native 'Call (CompileScript "FCVertibirdTest.txt") 1' | Out-Null
    Wait-Input
    Press-A
    $end=[DateTime]::UtcNow.AddSeconds(28)
    do { Start-Sleep -Milliseconds 400; $mode=(Get-Addon).seatContext } until ($mode -eq 2 -or [DateTime]::UtcNow -gt $end)
    Assert-Equal $mode 2 'Native takeoff selects the flight height context'
    $flightState="$script:Session\flight-state.json"
    $end=[DateTime]::UtcNow.AddSeconds(20)
    $controlled=$false
    do {
        Start-Sleep -Milliseconds 300
        try {
            if((Get-Item -LiteralPath $flightState).LastWriteTimeUtc -lt $activated){continue}
            $flight=Get-Content -LiteralPath $flightState -Raw | ConvertFrom-Json
            $controlled=$flight.live -eq 1 -and $flight.controlling -eq 1
        }catch{}
    } until($controlled -or [DateTime]::UtcNow -gt $end)
    Assert-Equal $controlled $true 'Native controls become available before testing the landing button'
    if (!$readOnly) {
        Open-Height 2
        Step-Height -1
        Step-Height -1
        Step-Height -1
        Step-Height 1
        Near (Get-Addon).heightOffset -.02 'Flight height can be lowered and raised independently'
        Down
        Press-A
        Near (Get-Addon).heightOffset -.02 'Ground calibration cannot reset the flight seat'
        Close-Height
    }
    Near (Get-Addon).heightOffset -.02 'Flight restores its own saved preset'
    Send-XR 'btn b press 350'
    $end=[DateTime]::UtcNow.AddSeconds(28)
    do { Start-Sleep -Milliseconds 500; $mode=(Get-Addon).seatContext } until ($mode -eq 0 -or [DateTime]::UtcNow -gt $end)
    Assert-Equal $mode 0 'Landing restores the ground setting'
    Near (Get-Addon).heightOffset .55 'Flight edit leaves ground height intact'
}
