$ErrorActionPreference='Stop'
. "$PSScriptRoot/runtime-helpers.ps1"
Send-XR @('spectator off','capture off','pace free 60','input clear','profile touch','head valid on','btn a press 150')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 6
for($i=0; $i -lt 5 -and (Get-Native 'GetActiveMenuMode') -eq 1001; ++$i){
    Send-Game 'MenuTapKey 28' | Out-Null
    Start-Sleep -Milliseconds 400
}
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Native world is live'
Send-Game @('player.SetWeaponOut 0','set GameHour to 14','sc_projected_on','TogglePipBoyLight 1') | Out-Null
function Test-StockWrist([string]$scene) {
    Send-XR @('head to 0 1.11 0 6 -32 0 650','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
    Start-Sleep -Milliseconds 1200
    Save-Eyes "wrist-parity-$scene-flat" | Out-Host
    Send-XR 'hand l to grip .1695 1.0466 -.1768 -130 27 -147 950'
    Start-Sleep -Milliseconds 1550
    Save-Eyes "wrist-parity-$scene-turned" | Out-Host
    Send-XR 'head to .035 1.11 0 12 -27 0 600'
    Start-Sleep -Milliseconds 850
    Save-Eyes "wrist-parity-$scene-lean" | Out-Host
}
Test-StockWrist 'daylight'
Send-Game 'coc SLGoodspringsCaveINT' | Out-Null
Start-Sleep -Seconds 6
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetGhost 1','TogglePipBoyLight 1') | Out-Null
Test-StockWrist 'cave'
