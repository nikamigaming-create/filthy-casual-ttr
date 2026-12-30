. "$PSScriptRoot/runtime-helpers.ps1"
Send-XR @('input clear','profile touch','head valid on')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game 'CloseAllMenus' | Out-Null
& "$PSScriptRoot/film-voice-idle.ps1"
