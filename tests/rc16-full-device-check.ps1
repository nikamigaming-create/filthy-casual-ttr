. "$PSScriptRoot\runtime-helpers.ps1"
$statePath="$script:Session\wrist-settings-state.json"
Remove-Item -LiteralPath $statePath -ErrorAction SilentlyContinue
function Device { try { Get-Content -LiteralPath $statePath -Raw|ConvertFrom-Json } catch {} }
function Click-Menu([int]$Id) {
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $Id)|Out-Null
    Start-Sleep -Milliseconds 520
}
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.10 0 0 -12 0','btn a press 180')
Send-Game 'load FC_RC16_Base_And_Squad'|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;++$i){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 450}
Park-Hands
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'New base and squad save reloads into gameplay'
Assert-Equal ((Get-Native 'J3XVertibirdAIQuest.iAlphaUnits') -ge 2) $true 'Native squad survives reloading the base save'
Send-Game 'TogglePipBoy 1002'|Out-Null
Start-Sleep -Milliseconds 1050
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'Opened full native Pip-Boy'
Click-Menu 7101
for($i=0;$i -lt 7 -and (Device).title -ne 'ROBCO SETTLEMENTS';++$i){Click-Menu 7119}
Assert-Equal (Device).title 'ROBCO SETTLEMENTS' 'The full Pip-Boy hosts the same settlement hub'
Assert-Equal (Device).onArm 0 'Settlement hub uses native menu tiles in the full Pip-Boy'
Save-Eyes 'rc16-pipboy-native-full-hub'|Out-Host
Click-Menu 7122
Assert-Equal (Device).title 'TROOP COMMAND' 'Troop Command opens on the full Pip-Boy'
Save-Eyes 'rc16-pipboy-native-full-command'|Out-Host
