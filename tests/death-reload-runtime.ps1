Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 180')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetAV CarryWeight 5000','TogglePipBoyLight 0','save FC_QA_DeathReload_20261114')|Out-Null
Start-Sleep -Seconds 2
for($i=0;$i -lt 8 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 500}
Send-Game 'TogglePipBoyLight 1'|Out-Null
Send-XR @('hand l grip pose -.22 .95 -.46 0 10 0','stick l 0 0')
Start-Sleep -Seconds 2
$before=Get-Addon
Assert-Equal $before.wristLight.beamVisible $true 'Beam visible before death'
Save-Eyes 'death-light-before'|Out-Null
Send-XR 'hand l grip pose -.22 .95 -.46 35 10 0';Start-Sleep -Milliseconds 500
$after=Get-Addon
$d=0;for($j=0;$j -lt 3;$j++){$d+=[Math]::Pow(($after.wristLight.direction[$j]-$before.wristLight.direction[$j]),2)}
Assert-Equal ($d -gt .05) $true 'Beam direction responds to wrist rotation'
Send-Game 'player.RestoreAV ActionPoints 500'|Out-Null
$ap=Get-Native 'player.GetAV ActionPoints'
Send-Game ('player.DamageAV ActionPoints '+($ap-2))|Out-Null
Send-XR 'stick l 0 1';Start-Sleep -Seconds 3
$a=Get-Addon;$a.sprint|ConvertTo-Json -Compress|Write-Output
Assert-Equal $a.sprint.active $false 'Sprint exhausts low AP despite regeneration'
Send-Game 'player.RestoreAV ActionPoints 500'|Out-Null;Start-Sleep -Milliseconds 400
Assert-Equal (Get-Addon).sprint.active $false 'AP refill cannot restart held sprint'
Send-XR 'stick l 0 0';Start-Sleep -Milliseconds 300
Send-XR 'stick l 0 1';Start-Sleep -Milliseconds 400
Assert-Equal (Get-Addon).sprint.active $true 'Neutral then forward rearms sprint'
Send-Game 'player.Kill'|Out-Null;Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).sprint.active $false 'Death stops sprint'
Send-Game 'load FC_QA_DeathReload_20261114'|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Start-Sleep -Seconds 3
$a=Get-Addon;$a.wristLight|ConvertTo-Json -Compress|Write-Output
Assert-Equal $a.wristLight.nativeOn $true 'Active flashlight restored after death reload'
Assert-Equal $a.wristLight.beamVisible $true 'Beam reattached and visible after death reload'
Assert-Equal $a.sprint.active $false 'Held forward cannot resume sprint across load'
Save-Eyes 'death-light-reloaded'|Out-Null
Send-XR 'stick l 0 0';Start-Sleep -Milliseconds 400
Send-XR 'stick l 0 1';Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).sprint.active $true 'Sprint works after deliberate post-load release and press'
Send-XR 'input clear'
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Milliseconds 500
Send-Game 'load FC_QA_DeathReload_20261114'|Out-Null;Start-Sleep -Seconds 7
Assert-Equal (Get-Addon).wristLight.nativeOn $false 'Deliberately switched-off light remains off across reload'
Write-Output 'PASS death/load, AP exhaustion, wrist aiming and light-off lifecycle.'

