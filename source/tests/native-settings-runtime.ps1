. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
Send-Game @('player.SetPos X 225','player.SetPos Y -275','player.SetPos Z 3457','player.SetAngle Z 0') | Out-Null

$deviceState = Join-Path $script:Session 'wrist-settings-state.json'
function Device {
    for ($i=0; $i -lt 15; ++$i) {
        try { return Get-Content -LiteralPath $deviceState -Raw | ConvertFrom-Json }
        catch { Start-Sleep -Milliseconds 80 }
    }
    throw 'The native Filthy Casuals page did not report'
}
function Tap([string]$Button) { Send-XR "btn $Button press 155"; Start-Sleep -Milliseconds 375 }
function Stick([string]$Position) {
    Send-XR "stick r $Position"
    Start-Sleep -Milliseconds 120
    Send-XR 'stick r 0 0'
    Start-Sleep -Milliseconds 220
}
function Choose([int]$Row) {
    $current=(Device).selected
    for($i=0;$i -lt [Math]::Abs($Row-$current);++$i){
        if($current -lt $Row){Stick '0 -1'}else{Stick '0 1'}
    }
    Assert-Equal (Device).selected $Row 'The controller highlights the requested row'
    Tap 'a'
}
function MenuButton([int]$Id) {
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $Id) | Out-Null
    Start-Sleep -Milliseconds 450
}

Remove-Item -LiteralPath $deviceState -ErrorAction SilentlyContinue
Send-XR @('head pose 0 1.11 0 8 -29 0','hand l to grip -.07 .97 -.45 -12 47 152 1050','hand r to grip -.045 .96 -.28 0 -15 0 750')
Start-Sleep -Milliseconds 1250
Send-XR 'trigger r .96'
Start-Sleep -Milliseconds 175
Send-XR 'trigger r 0'
Start-Sleep -Milliseconds 475
Send-XR 'hand r to grip .26 .82 -.31 5 36 9 520'
Start-Sleep -Milliseconds 650
Send-XR 'click r press 170'
Start-Sleep -Milliseconds 650
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Wrist-Boy settings leave the world live'
Assert-Equal (Device).onArm 1 'General Settings is on the native wrist device'
Assert-Equal (Device).page 9 'General Settings opens first'
Assert-Equal (Get-Addon).heightMenu $false 'The standalone settings HUD remains closed'
Send-XR @('head to 0 1.11 0 6 -32 0 850','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 1050')
Start-Sleep -Milliseconds 1250
$original=(Device).firstValue
$alternative=if($original -eq 'MANUAL'){'AUTOMATIC'}else{'MANUAL'}
Tap 'a'
Assert-Equal (Device).firstValue $alternative 'A changes native reload mode in the Wrist-Boy'
Save-Eyes 'native-settings-wrist' | Out-Host

foreach($entry in @(@(1,1),@(2,2),@(3,3),@(4,6),@(5,10))){
    Choose $entry[0]
    Assert-Equal (Device).page $entry[1] 'Settings category opens inside the same screen'
    Tap 'b'
    Assert-Equal (Device).page 9 'B returns to General Settings'
}
Choose 4
Choose 0
Assert-Equal (Device).page 7 'Hands opens in the Wrist-Boy'
Tap 'b'
Choose 1
Assert-Equal (Device).page 8 'Walking opens in the Wrist-Boy'
Tap 'b'
Tap 'b'
Choose 6
Assert-Equal (Device).page 11 'Controller mapping opens inside the Wrist-Boy'
Save-Eyes 'native-settings-controls' | Out-Host
Tap 'b'
Assert-Equal (Device).page 9 'Controller remapping returns to device settings'
Tap 'b'
Park-Hands

Send-Game 'TogglePipBoy 1002' | Out-Null
Start-Sleep -Milliseconds 1000
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'Native large Pip-Boy Inventory menu is open'
Assert-Equal (Get-Native 'IsComponentLoaded "InventoryMenu/GLOW_BRANCH/RobCoEyebotWrist/Settings"') 1 'Settings tiles load into the native Pip-Boy tree'
MenuButton 7101
Assert-Equal (Device).onArm 0 'The native Pip-Boy uses its large menu surface'
Assert-Equal (Device).firstValue $alternative 'Both devices read the same setting'
MenuButton 7120
Assert-Equal (Device).firstValue $original 'Native Pip-Boy reload button restores the original value'
Save-Eyes 'native-settings-pipboy' | Out-Host
MenuButton 7116
Send-Game 'CloseActiveMenu 1' | Out-Null
Start-Sleep -Milliseconds 450
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Closing native settings returns to gameplay'
Send-Game 'sc_settings' | Out-Null
Start-Sleep -Milliseconds 420
Assert-Equal (Get-Addon).heightMenu $true 'The larger standalone settings HUD is still available'
Tap 'b'
