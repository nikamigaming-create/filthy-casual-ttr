. "$PSScriptRoot/runtime-helpers.ps1"
Send-XR @('input clear','profile touch','head valid on')
Start-Sleep -Seconds 8
Send-Game 'load FC_Arcade_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game 'CloseAllMenus' | Out-Null
& "$PSScriptRoot/flashlight-materials.ps1"