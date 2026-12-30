. "$PSScriptRoot/runtime-helpers.ps1"

function Test-PurchasedCar([string]$slot,[string]$form,[string]$name) {
    Send-XR @('input clear','profile touch','head pose 0 1.65 0 0 0 0')
    Send-Game "load $slot" | Out-Null
    Start-Sleep -Seconds 5
    for ($i=0; $i -lt 15 -and (Get-Native 'GetActiveMenuMode') -eq 1001; $i++) {
        Send-Game 'MenuTapKey 28' | Out-Null
        Start-Sleep -Milliseconds 250
    }
    $fn='Call (CompileScript "FCChetDelivered.txt") (GetFormFromMod "UmDrivingVIIIb.esp" "'+$form+'")'
    $ref=Get-Native "$fn 0"
    if (!$ref) { throw "Missing purchased $name" }
    Get-Native "$fn 1" | Out-Null
    Start-Sleep -Seconds 2
    Assert-Equal (Get-Native 'UmDriveQuest.CurrentCarRef') $ref "$name selects its purchased reference"
    Assert-Equal (Get-Addon).seatContext 1 "$name activates Filthy driving"
    Send-XR @('head pose 0 1.65 0 0 -58 0','hand l grip pose -0.18 1.18 -0.35 0 0 0','hand r grip pose 0.18 1.18 -0.35 0 0 0')
    Start-Sleep -Milliseconds 350
    Save-Eyes "chet-$name" | Out-Null
    $x=Get-Native 'UmDriveQuest.CurrentCarRef.GetPos X'
    $y=Get-Native 'UmDriveQuest.CurrentCarRef.GetPos Y'
    Send-XR @('trigger r .98','stick l .4 0')
    Start-Sleep -Seconds 2
    $dx=(Get-Native 'UmDriveQuest.CurrentCarRef.GetPos X')-$x
    $dy=(Get-Native 'UmDriveQuest.CurrentCarRef.GetPos Y')-$y
    $wheel=Get-Content "$script:Session/vehicle-state.json" -Raw | ConvertFrom-Json
    $travel=[math]::Sqrt($dx*$dx+$dy*$dy)
    Write-Output "$name travel $travel, throttle $($wheel.gas), steer $($wheel.steer)"
    Assert-Equal ($wheel.gas -gt .5 -and $wheel.steer -gt .2) $true "$name receives throttle and steering"
    Assert-Equal ($travel -gt 20) $true "$name moves from its delivery position"
    Send-XR @('trigger r 0','stick l center','btn b press 180')
    Start-Sleep -Seconds 2
    Assert-Equal (Get-Addon).seatContext 0 "$name exits to foot"
}
Test-PurchasedCar 'FC_Chet_Red_Jeep_Outside' '00CED9' 'red-jeep'
Test-PurchasedCar 'FC_Chet_Black_Car_Outside' '007B0B' 'black-car'
