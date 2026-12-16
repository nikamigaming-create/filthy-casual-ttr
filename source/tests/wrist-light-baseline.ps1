$ErrorActionPreference='Stop'
Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 180')
Send-Game @('load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('coc SLGoodspringsCaveINT','player.SetWeaponOut 0','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 10
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetGhost 1')|Out-Null
Start-Sleep -Seconds 3
Send-XR @('hand l to grip -0.22 0.95 -0.46 0 10 0 1200','hand r to grip 0.25 0.7 -0.25 0 25 0 1200')
Start-Sleep -Seconds 2
& py -3.11 C:\Users\Developer\Documents\Codex\2026-11-07\ho\inspect-lamp-native.py
Save-Eyes 'wrist-light-baseline-before'
Send-Game @('TogglePipBoyLight 1')|Out-Null
Start-Sleep -Seconds 3
$a=Get-Addon;$a.wristLight|ConvertTo-Json|Write-Output
Save-Eyes 'wrist-light-baseline-on'
Send-XR @('hand l to grip -0.15 0.95 -0.5 25 0 0 1500')
Start-Sleep -Seconds 2
Save-Eyes 'wrist-light-baseline-aim'
Send-Game @('TogglePipBoyLight 0')|Out-Null
Start-Sleep -Milliseconds 500
Save-Eyes 'wrist-light-baseline-off'
