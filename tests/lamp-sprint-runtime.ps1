Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 180')
Send-Game 'load FC_Night_Fleet_Test_20261114'|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 8 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 500}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetAV CarryWeight 5000','set GameHour to 11','player.RestoreAV ActionPoints 500')|Out-Null
$z=(Get-Native 'GetTerrainHeight -53350 -83500')+5
function Reset-Run {Send-XR 'stick l 0 0';Send-Game @('player.SetPos X -53350','player.SetPos Y -83500',('player.SetPos Z '+$z),'player.SetAngle Z 180','player.RestoreAV ActionPoints 500')|Out-Null;Start-Sleep -Milliseconds 700}
function Sample-Run {
 Send-XR 'stick l 0 1';Start-Sleep -Milliseconds 300
 $x=Get-Native 'player.GetPos X';$y=Get-Native 'player.GetPos Y';$clock=[Diagnostics.Stopwatch]::StartNew()
 Start-Sleep -Milliseconds 1500
 $x2=Get-Native 'player.GetPos X';$y2=Get-Native 'player.GetPos Y';$seconds=$clock.Elapsed.TotalSeconds
 $a=Get-Addon;Send-XR 'stick l 0 0'
 [pscustomobject]@{speed=[Math]::Sqrt(($x2-$x)*($x2-$x)+($y2-$y)*($y2-$y))/$seconds;state=$a.sprint}
}
function Toggle-Sprint {
 Send-XR 'input clear';Send-Game 'sc_settings'|Out-Null;Send-XR 'click r press 120';Start-Sleep -Milliseconds 300;Send-XR 'btn a press 120';Start-Sleep -Milliseconds 300;Send-XR 'btn b press 120';Start-Sleep -Milliseconds 300;Send-XR 'btn b press 120';Start-Sleep -Milliseconds 300
}
Reset-Run
$fast=Sample-Run
Toggle-Sprint
Assert-Equal (Get-Addon).sprint.enabled $false 'Baseline sprint disabled'
Reset-Run
$normal=Sample-Run
Toggle-Sprint
$ratio=$fast.speed/$normal.speed
Write-Output "Measured speed: normal=$($normal.speed), sprint=$($fast.speed), ratio=$ratio"
Assert-Equal ($ratio -gt 1.7 -and $ratio -lt 2.3) $true 'Measured native displacement approximately doubles at tip'
Reset-Run
Send-XR 'stick l 0.6 0.8';Start-Sleep -Milliseconds 400
Assert-Equal (Get-Addon).sprint.active $true 'Forward diagonal rim stays sprint'
Send-XR 'stick l 0 0.93';Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).sprint.active $true 'Small rim wobble does not cut sprint'
Send-XR 'stick l 0 0.8';Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).sprint.active $false 'Easing off exits sprint immediately'
Send-XR 'stick l 0 1';Start-Sleep -Milliseconds 350
Assert-Equal (Get-Addon).sprint.active $true 'Returning to tip re-enters sprint'
$ap=Get-Native 'player.GetAV ActionPoints';Send-Game ('player.DamageAV ActionPoints '+($ap-.05))|Out-Null;Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).sprint.active $false 'Exhausted sprint stops'
Send-Game 'player.RestoreAV ActionPoints 500'|Out-Null
Send-XR 'stick l 0 .89';Start-Sleep -Milliseconds 150;Send-XR 'stick l 0 1';Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).sprint.active $false 'Near-rim wobble cannot rearm exhausted sprint'
Send-XR 'stick l 0 0';Start-Sleep -Milliseconds 300;Send-XR 'stick l 0 1';Start-Sleep -Milliseconds 400
Assert-Equal (Get-Addon).sprint.active $true 'Clear release reliably rearms sprint'
Send-XR 'input clear'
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
@{normal=$normal.speed;sprint=$fast.speed;ratio=$ratio;pid=(Get-Addon).pid}|ConvertTo-Json|Set-Content "$script:Repo\evidence\lamp-sprint-speed.json"
Write-Output 'PASS lamp and sprint combined runtime.'
