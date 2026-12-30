Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 180')
Send-Game 'load FC_Night_Fleet_Test_20261114'|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 8 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 500}
Park-Hands
Send-Game 'player.SetGhost 1'|Out-Null
Send-Game @('coc SLGoodspringsCaveINT','TogglePipBoyLight 0')|Out-Null;Start-Sleep -Seconds 10
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0')|Out-Null
Send-XR @('hand l grip pose -.18 1.0 -.38 0 10 0','hand r grip pose .25 .65 -.15 0 0 0');Start-Sleep -Seconds 2
Save-Eyes 'lamp-housing-off'|Out-Null
Send-Game 'TogglePipBoyLight 1'|Out-Null;Start-Sleep -Seconds 2
Save-Eyes 'lamp-housing-on'|Out-Null
$a=Get-Addon
Assert-Equal $a.wristLight.lampBound $true 'Actual lamp housing loaded'
Assert-Equal ([Math]::Abs($a.wristLight.lampScale-1) -lt .01) $true 'Lamp physical scale stays fixed independently of beam length'
Assert-Equal $a.wristLight.beamVisible $true 'Lamp and beam unculled while switched on'
Send-XR 'hand l grip pose -.18 1.0 -.38 60 10 0';Start-Sleep -Seconds 1
Save-Eyes 'lamp-housing-turned'|Out-Null
$b=Get-Addon;$dot=0;for($i=0;$i -lt 3;$i++){$dot+=$a.wristLight.direction[$i]*$b.wristLight.direction[$i]}
Assert-Equal ($dot -lt .95) $true 'Housing and beam follow wrist orientation'
Send-Game 'save FC_QA_LampSprint'|Out-Null;Start-Sleep -Seconds 2
Send-Game 'load FC_QA_LampSprint'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 400}
Start-Sleep -Seconds 1
Assert-Equal (Get-Addon).wristLight.beamVisible $true 'Lamp rebinds after reload'
Save-Eyes 'lamp-housing-reload'|Out-Null
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).wristLight.beamVisible $false 'Lamp hides cleanly when off'
Write-Output 'PASS lamp runtime'
