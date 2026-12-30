. "$PSScriptRoot/runtime-helpers.ps1"
Send-XR @('capture off','input clear','profile touch','head pose 0 1.1 0 0 -8 0')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0','player.MoveTo FF002D90 0 -135 0') | Out-Null
Start-Sleep -Seconds 2
Get-Native 'Call (CompileScript "FCVehicleTest.txt") "FF002D90" 3' | Out-Null
Get-Native 'Call (CompileScript "FCVehicleTest.txt") "FF002D90" 1' | Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).seatContext 1 'Radio test is seated in the saved truck'
& "$PSScriptRoot/vehicle-radio-check.ps1"
