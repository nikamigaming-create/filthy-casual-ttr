. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment

Assert-Equal (Get-Native 'player.GetItemCount (GetFormFromMod "RobCo Eyebot.esp" "000801")') 1 'Inventory contains one Eyebot Remote'
Send-Game 'DispatchEvent "RobCo:EyebotRemote" (ar_Map "remote"::1)' | Out-Null
Start-Sleep -Milliseconds 3200
$trace = Join-Path $script:Session 'eyebot-native-commands.json'
if (Test-Path -LiteralPath $trace) { Get-Content -LiteralPath $trace | Write-Host }
Save-Eyes 'eyebot-native-commands' | Out-Host
$shown = Get-Native 'MenuMode 1001'
if (!$shown) {
    Send-Game 'MessageBoxExAlt ({int qaChoiceIndex} => Print "RobCo QA choice") "^RobCo Eyebot^Camera control|Close"' | Out-Null
    Start-Sleep -Milliseconds 450
    Write-Host "Stock JIP callback dialog visible: $(Get-Native 'MenuMode 1001')"
    Send-Game 'CloseAllMenus' | Out-Null
}
Assert-Equal $shown 1 'The remote opens the native RobCo Eyebot command menu'

$ref = '(GetFormFromMod "RobCo Eyebot.esp" "000802")'
$open = 'Call ({{ref robotRef}} => robotRef.Activate player 1) {0}' -f $ref
Send-Game 'CloseAllMenus' | Out-Null
Start-Sleep -Milliseconds 650
Send-Game $open | Out-Null
Start-Sleep -Milliseconds 900
Assert-Equal (Get-Native 'MenuMode 1001') 1 'Activating the deployed Eyebot opens its command menu again'

function Select-First {
    Send-XR 'btn a press 170'
    Start-Sleep -Milliseconds 450
    if ((Get-Native 'MenuMode 1001') -eq 1) {
        Send-Game 'MenuTapKey 28' | Out-Null
        Start-Sleep -Milliseconds 450
    }
}
Select-First
Start-Sleep -Milliseconds 625
Assert-Equal (Get-Native 'MenuMode 1001') 0 'Choosing Stay closes the native menu'
Send-Game $open | Out-Null
Start-Sleep -Milliseconds 800
$parked = Get-Content -LiteralPath $trace -Raw | ConvertFrom-Json
Assert-Equal $parked.state 2 'The native Stay choice parks the recording lens'
Save-Eyes 'eyebot-parked-commands' | Out-Host
Select-First
Start-Sleep -Milliseconds 550
Assert-Equal (Get-Native 'MenuMode 1001') 0 'Take a Snap dismisses the menu'
Save-Eyes 'eyebot-native-crt' | Out-Host
Send-XR 'head to .27 1.0 0 17 -19 0 900'
Start-Sleep -Milliseconds 1350
Save-Eyes 'eyebot-native-crt-side' | Out-Host
Send-Game 'CloseAllMenus' | Out-Null
