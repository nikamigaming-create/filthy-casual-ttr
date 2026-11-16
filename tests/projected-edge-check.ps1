Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('spectator off','capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('coc SLGoodspringsCaveINT','player.SetWeaponOut 0')|Out-Null;Start-Sleep -Seconds 9
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetGhost 1','TogglePipBoyLight 1')|Out-Null
Send-XR 'hand l to grip -0.22 0.95 -0.46 0 50 0 1200';Start-Sleep -Seconds 2

Send-XR 'hand l to grip -0.22 0.95 -0.46 -32 50 0 1000';Start-Sleep -Seconds 2
Save-Eyes 'projected-edge-haze-on'|Out-Null
Send-Game 'sc_haze_off'|Out-Null;Start-Sleep -Seconds 1
Save-Eyes 'projected-edge-haze-off'|Out-Null
Send-Game 'sc_projected_off'|Out-Null;Start-Sleep -Seconds 2
Save-Eyes 'projected-edge-native'|Out-Null
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Seconds 1
Save-Eyes 'projected-edge-light-off'|Out-Null
Write-Output 'Edge isolation captured'
