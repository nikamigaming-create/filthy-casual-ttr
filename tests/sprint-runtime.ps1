$ErrorActionPreference='Stop'
Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 180')
Send-Game @('load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.RestoreAV ActionPoints 500','player.SetAV CarryWeight 5000')|Out-Null
Assert-Equal (Get-Addon).sprint.installed $true 'Exact-build sprint adapter installed'
Assert-Equal (Get-Addon).sprint.enabled $true 'Sprint defaults on'
$normal=Get-Native 'player.GetAV SpeedMult'
Send-XR @('stick l 0 0.85');Start-Sleep -Milliseconds 600
Assert-Equal (Get-Addon).sprint.active $false 'Below tip stays ordinary movement'
$before=Get-Addon
Send-XR @('stick l 0 1');Start-Sleep -Milliseconds 1700
$a=Get-Addon
$a.sprint|ConvertTo-Json -Compress|Write-Output
Assert-Equal $a.sprint.active $true 'Full-forward tip activates sprint'
Assert-Equal ($a.sprint.applied -gt $before.sprint.applied) $true 'Native player movement path executes'
Assert-Equal ($a.sprint.ap -lt $before.sprint.ap) $true 'Sprint drains actual AP'
Send-XR @('stick l 0 0.8');Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).sprint.active $false 'Easing off ends sprint'
Assert-Equal (Get-Native 'player.GetAV SpeedMult') $normal 'SpeedMult remains unchanged'
Send-XR @('input clear');Send-Game @('sc_settings')|Out-Null
Send-XR @('click r press 120');Start-Sleep -Milliseconds 400
Send-XR @('stick r 0 1');Start-Sleep -Milliseconds 550
Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 300
Assert-Equal ((Get-Addon).sprint.apPerSecond -gt 15) $true 'AP cost adjusts in settings'
Send-XR @('btn a press 120');Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).sprint.enabled $false 'Sprint can be disabled in settings'
Send-XR @('btn a press 120');Start-Sleep -Milliseconds 300
Send-XR @('btn b press 120');Start-Sleep -Milliseconds 300
Send-XR @('btn b press 120');Start-Sleep -Milliseconds 300
Save-Eyes 'sprint-runtime'

