. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12')|Out-Null
Start-Sleep -Seconds 2
$a=Get-Addon
Assert-Equal $a.worldLighting.requested 3 'Both effects enabled from INI'
Assert-Equal $a.worldLighting.sun 1 'Exterior sunlight enabled'
Send-Game 'coc SLGoodspringsCaveINT'|Out-Null;Start-Sleep -Seconds 10
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','TogglePipBoyLight 1')|Out-Null
Send-XR 'hand l to grip -.22 .95 -.46 0 50 0 700';Start-Sleep -Seconds 3
$a=Get-Addon
Assert-Equal $a.worldLighting.sun 0 'No retained exterior sun inside cave'
Assert-Equal $a.worldLighting.lamp 1 'Lamp shadows remain enabled indoors'
Assert-Equal $a.worldLighting.failures 0 'No renderer failures'
Save-Eyes 'world-lighting-interior-final'|Out-Null
$a.worldLighting|ConvertTo-Json|Set-Content "$script:Repo\work\world-lighting-interior.json"
Write-Output 'PASS final interior/exterior regression'
