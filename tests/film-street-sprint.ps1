. "$PSScriptRoot/runtime-helpers.ps1"
Send-XR @('input clear','profile touch','head pose 0 1.11 0 0 0 0')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','set GameHour to 11','player.SetWeaponOut 0','player.RestoreAV ActionPoints 250') | Out-Null
Park-Hands
Send-XR @('hand l to grip -.22 .77 -.23 3 45 -7 800','hand r to grip .21 .78 -.24 -3 42 8 850')
Start-Sleep -Seconds 2
$startX = Get-Native 'player.GetPos X'
$startY = Get-Native 'player.GetPos Y'
Send-XR 'stick l 0 .42'; Start-Sleep -Seconds 2
Send-XR 'stick l 0 .83'; Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).sprint.active $false 'Ordinary street movement leaves sprint idle'
$ap = Get-Native 'player.GetAV ActionPoints'
Send-XR 'stick l 0 1'
try {
    Start-Sleep -Milliseconds 800
    Assert-Equal (Get-Addon).sprint.active $true 'The stick tip starts sprint in the street'
    Send-XR @('hand r to grip .18 .85 -.30 9 35 5 430','hand l to grip -.20 .73 -.13 3 50 -3 430')
    Start-Sleep -Milliseconds 470
    Send-XR @('hand l to grip -.17 .84 -.29 1 40 -5 480','hand r to grip .21 .75 -.14 10 50 3 470')
    Start-Sleep -Milliseconds 550
    Assert-Equal ((Get-Native 'player.GetAV ActionPoints') -lt $ap) $true 'Street sprint spends AP'
} finally { Send-XR 'stick l 0 0' }
Start-Sleep -Milliseconds 700
Assert-Equal (Get-Addon).sprint.active $false 'Releasing the stick stops sprint'
$dx=(Get-Native 'player.GetPos X')-$startX
$dy=(Get-Native 'player.GetPos Y')-$startY
Assert-Equal (($dx*$dx+$dy*$dy) -gt 10000) $true 'Player crossed more than 100 world units'
Start-Sleep -Seconds 2
