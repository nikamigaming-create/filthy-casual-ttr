. "$PSScriptRoot\runtime-helpers.ps1"

$statePath = "$script:Session\wrist-settings-state.json"
Remove-Item -LiteralPath $statePath -ErrorAction SilentlyContinue
function Device { Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json }
function Tap([string]$Button) { Send-XR "btn $Button press 165"; Start-Sleep -Milliseconds 420 }
function Click-Stick { Send-XR 'click r press 170'; Start-Sleep -Milliseconds 450 }
function Is-Settlements {
    if (!(Test-Path -LiteralPath $statePath)) { return $false }
    (Device).page -eq 13
}

Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.10 0 0 -12 0','btn a press 180')
Send-Game 'load FC_Base_Grounded_Fleet' | Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 5 -and (Get-Addon).menu;++$i){Tap 'a'}
Park-Hands
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Fleet base loaded in live gameplay'
Assert-Equal (Get-Addon).featureMask 0x7FFFFF 'All 23 add-on and core feature flags are active'

# The normal lamp must continue shading after the scene-wide renderer removal.
Send-Game 'TogglePipBoyLight 1' | Out-Null
Start-Sleep -Milliseconds 1700
$lighting = Get-Addon
Assert-Equal ($lighting.wristLight.projectedDraws -gt 0) $true 'The projected wrist lamp still renders'
Assert-Equal ($lighting.lampShadow.maps -gt 0) $true 'The lamp still has its own shadow map'
Send-Game 'TogglePipBoyLight 0' | Out-Null

# Seed a genuine Forts resident in the temporary runtime only. The home item
# uses the same inventory ownership condition as an original Forts hire.
$resident = Get-Native 'ListGetNthForm aaaWFSettlerRefs 0'
Assert-Equal ($resident -ne 0) $true 'The native resident list is available'
$residentId = '{0:X8}' -f ([long]$resident -band 4294967295)
Send-Game @("$residentId.Enable", "$residentId.MoveTo player 145 150 0",
    ('Call ({ref actor, ref housing} => actor.AddItem housing 1 1) (StringToRef "'+$residentId+'") (ListGetNthForm aaaSandBoxShelterFlagsList 0)')) | Out-Null

Send-XR @('head to 0 1.11 0 8 -29 0 620','hand l to grip -.07 .97 -.45 -12 47 152 850','hand r to grip -.045 .96 -.28 0 -15 0 750')
Start-Sleep -Milliseconds 1080
Send-XR 'hand r to grip .26 .82 -.31 5 36 9 560'; Start-Sleep -Milliseconds 850
Click-Stick
if (!(Test-Path -LiteralPath $statePath)) {
    Send-XR 'hand r to grip -.045 .96 -.28 0 -15 0 430'; Start-Sleep -Milliseconds 600
    Send-XR 'trigger r .96'; Start-Sleep -Milliseconds 180; Send-XR 'trigger r 0'
    Start-Sleep -Milliseconds 630
    Send-XR 'hand r to grip .26 .82 -.31 5 36 9 540'; Start-Sleep -Milliseconds 700
    Click-Stick
}
Assert-Equal (Device).onArm 1 'Filthy Casuals uses the worn Wrist-Boy'
Send-XR @('head to 0 1.11 0 6 -32 0 850','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 1050')
Start-Sleep -Milliseconds 1300
for ($i=0;$i -lt 6 -and !(Is-Settlements);++$i){Tap 'x'}
Assert-Equal (Is-Settlements) $true 'RobCo Settlements opens on the wrist'
Assert-Equal (Device).count 3 'Build, Settlers, and Troop Command are grouped together'
Click-Stick; Tap 'a'
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'The roster stays on the wrist during live gameplay'
Assert-Equal (Device).note 'Select a settler for orders.' 'The wrist shows a real Forts resident'
Tap 'a'
Assert-Equal (Device).count 3 'A resident has assign, call over, and send to work actions'
Tap 'a'
Assert-Equal (Device).note 'Forts checks that the building can accept a worker.' 'The native job catalog opens inside the wrist'
Save-Eyes 'rc16-wrist-settlement-jobs' | Out-Host
Tap 'b'; Click-Stick; Tap 'a'
Assert-Equal (Device).note 'Settler called over.' 'The actual resident accepts the wrist order'
Tap 'b'; Tap 'b'; Click-Stick; Click-Stick; Tap 'a'
Assert-Equal (Device).note 'The probe points and issues orders in the world.' 'Troop mode opens inside the wrist'
Tap 'a'; Start-Sleep -Milliseconds 650
Assert-Equal (Device).firstValue 'SELECT' 'Native radio choices appear on the wrist'
Save-Eyes 'rc16-wrist-troop-command' | Out-Host
Tap 'b'; Tap 'b'
Park-Hands

Send-Game 'TogglePipBoy 1002' | Out-Null
Start-Sleep -Milliseconds 900
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'The large native Pip-Boy opens'
function Click-Menu([int]$Id) {
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $Id) | Out-Null
    Start-Sleep -Milliseconds 440
}
Click-Menu 7101
for($i=0;$i -lt 6 -and !(Is-Settlements);++$i){Click-Menu 7119}
Assert-Equal (Is-Settlements) $true 'The same hub opens on the full-size Pip-Boy'
Click-Menu 7121
Assert-Equal (Device).onArm 0 'The full-size Pip-Boy renders the same native roster'
Assert-Equal (Device).note 'Select a settler for orders.' 'Both screens use the same roster source'
Save-Eyes 'rc16-pipboy-settlement-roster' | Out-Host
