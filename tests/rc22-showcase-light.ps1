. "$PSScriptRoot/runtime-helpers.ps1"
Send-XR @('spectator off','capture off','pace free 60','input clear','head pose 0 1.1 0 0 -12 0','btn a press 150')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 6
Send-Game @('CloseAllMenus','coc SLGoodspringsCaveINT','player.SetWeaponOut 0') | Out-Null
Start-Sleep -Seconds 7
Park-Hands
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','sc_projected_on','TogglePipBoyLight 1') | Out-Null
Send-XR @('hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','head to 0 1.11 0 6 -32 0 700')
Start-Sleep -Milliseconds 1550
Write-Output 'SHOT Wrist lamp and cable'
Send-XR @('hand l to grip -.15 .96 -.44 -25 42 -12 2000','head to 0.025 1.1 0 -2 -13 0 2000')
Start-Sleep -Seconds 2
Send-XR @('hand l to grip -.22 .95 -.46 24 52 20 2800','head to -.025 1.1 0 8 -11 0 2800')
Start-Sleep -Seconds 3
Assert-Equal ((Get-Addon).wristLight.projectedDraws -gt 0) $true 'Wrist beam rendered during the scene'
Send-Game 'TogglePipBoyLight 0' | Out-Null
Start-Sleep -Milliseconds 950
Send-Game 'TogglePipBoyLight 1' | Out-Null
Start-Sleep -Milliseconds 950
