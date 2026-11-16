Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('spectator off','capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('coc SLGoodspringsCaveINT','player.SetWeaponOut 0')|Out-Null;Start-Sleep -Seconds 9
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetGhost 1','TogglePipBoyLight 1')|Out-Null
Send-XR 'hand l to grip -0.22 0.95 -0.46 0 50 0 1200';Start-Sleep -Seconds 2

Start-Sleep -Seconds 3
Save-Eyes 'projected-tunnel-on'|Out-Null
$a=Get-Addon;$a.wristLight|ConvertTo-Json|Set-Content "$script:Repo\work\projected-tunnel-state.json"
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Seconds 1
Save-Eyes 'projected-tunnel-off'|Out-Null
Send-Game 'TogglePipBoyLight 1'|Out-Null;Start-Sleep -Seconds 1
Send-XR 'hand l to grip -0.22 0.95 -0.46 25 50 0 1800';Start-Sleep -Seconds 2
Save-Eyes 'projected-tunnel-side'|Out-Null
Send-XR 'hand l to grip -0.22 0.95 -0.46 -32 50 0 1000';Start-Sleep -Seconds 2
Save-Eyes 'projected-rock'|Out-Null
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Seconds 1
Save-Eyes 'projected-rock-off'|Out-Null
Send-Game 'TogglePipBoyLight 1'|Out-Null
Send-XR @('video on','hand l to grip -0.22 0.95 -0.46 0 50 0 1000')
$id=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$record=Start-Process py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$id,'--seconds',12,'--out',"`"$script:Repo\evidence\projected-motion.mp4`"") -WindowStyle Hidden -PassThru
Start-Sleep -Seconds 2
Send-XR @('head to 0.08 1.1 0.05 12 -6 0 1800','hand l to grip -0.22 0.95 -0.46 -25 50 0 2000');Start-Sleep -Seconds 3
Send-XR @('head to -0.08 1.1 0 -12 -8 0 1800','hand l to grip -0.22 0.95 -0.46 25 50 0 2000');Start-Sleep -Seconds 3
Send-XR @('head to 0 1.1 0 0 -8 0 1600','hand l to grip -0.22 0.95 -0.46 0 50 0 1600')
if(!$record.WaitForExit(15000)){throw 'Projected recording timeout'};Send-XR 'video off'
Send-Game 'save FC_QA_LightFill'|Out-Null;Start-Sleep -Seconds 2
Send-Game 'load FC_QA_LightFill'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
$a=Get-Addon;Assert-Equal ($a.wristLight.projectedDraws -gt 0) $true 'Projected draws';Assert-Equal $a.wristLight.fillActive 0 'No point fill'
Save-Eyes 'projected-reload'|Out-Null
Send-Game 'load FC_Night_Fleet_Test_20261114'|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 22','TogglePipBoyLight 1')|Out-Null
Send-XR @('head pose 0 1.1 0 0 -8 0','hand l to grip -0.22 0.95 -0.46 0 35 0 1000');Start-Sleep -Seconds 2
Save-Eyes 'projected-night'|Out-Null
Save-Eyes 'projected-night-front'|Out-Null
$manifest=Get-Content "$script:Repo\work\base-grounded-fleet.json" -Raw|ConvertFrom-Json
$car=@($manifest.vehicles)[0];$x=[double]$car.x+210;$y=[double]$car.y-260;$yaw=[Math]::Atan2([double]$car.x-$x,[double]$car.y-$y)*180/[Math]::PI
Send-Game @("player.SetPosEx $x $y $([double]$car.z+20)","player.SetAngle Z $yaw")|Out-Null;Start-Sleep -Seconds 2
Send-XR 'hand l to grip -0.22 0.95 -0.46 -40 50 0 1000';Start-Sleep -Seconds 2
Save-Eyes 'projected-metal'|Out-Null
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Seconds 1
Save-Eyes 'projected-metal-off'|Out-Null
Send-Game 'TogglePipBoyLight 1'|Out-Null
Send-XR 'hand l to grip -0.22 0.95 -0.46 35 15 0 1500';Start-Sleep -Seconds 2
Save-Eyes 'projected-terrain'|Out-Null
$a=Get-Addon;$a.wristLight|ConvertTo-Json|Set-Content "$script:Repo\work\projected-validation-state.json"
Send-Game 'sc_projected_off'|Out-Null;Start-Sleep -Seconds 2
Assert-Equal ((Get-Addon).wristLight.fillActive -gt 0) $true 'Native backend fallback'
Send-Game 'sc_projected_on'|Out-Null;Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).wristLight.fillActive 0 'Projected backend restored'
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Seconds 1
$off=(Get-Addon).wristLight.projectedDraws;Start-Sleep -Seconds 1
Assert-Equal (Get-Addon).wristLight.projectedDraws $off 'No projected draws while off'
Write-Output 'PASS projected tunnel motion, reload and exterior capture'  
