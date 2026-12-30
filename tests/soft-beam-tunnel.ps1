Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('spectator off','capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('coc SLGoodspringsCaveINT','player.SetWeaponOut 0')|Out-Null;Start-Sleep -Seconds 9
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetGhost 1','TogglePipBoyLight 1')|Out-Null
Send-XR 'hand l to grip -0.22 0.95 -0.46 0 50 0 1200';Start-Sleep -Seconds 2
$tag=if($env:FC_SOFT_BEAM -eq '1'){'soft'}else{'hard'}
Save-Eyes "beam-$tag-wrist"|Out-Null
foreach($view in @(@('side','spectator pose 2.5 1.4 -3 65 -4 0'),@('near','spectator pose 1.6 1.3 -1 40 -5 0'),@('left','spectator pose -2.5 1.4 -3 -65 -4 0'))){
 Send-XR $view[1];Start-Sleep -Seconds 1
 Save-Eyes "beam-$tag-$($view[0])"|Out-Null
}
if($env:FC_SOFT_BEAM -eq '1'){
 Send-XR 'spectator pose 2.0 1.35 1.0 25 -5 0';Start-Sleep -Seconds 1
 Save-Eyes 'beam-soft-full'|Out-Null
 Send-XR @('spectator off','video on')
 $id=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
 $record=Start-Process py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$id,'--seconds',12,'--out',"`"$script:Repo\evidence\soft-beam-motion.mp4`"") -WindowStyle Hidden -PassThru
 Start-Sleep -Seconds 2
 Send-XR 'hand l to grip -0.22 0.95 -0.46 -25 50 0 1800';Start-Sleep -Seconds 3
 Send-XR 'hand l to grip -0.22 0.95 -0.46 25 50 0 1800';Start-Sleep -Seconds 3
 Send-XR 'hand l to grip -0.22 0.95 -0.46 0 50 0 1600'
 if(!$record.WaitForExit(15000)){throw 'Capture timeout'}
 Send-XR 'video off'
 Send-Game 'save FC_QA_LightFill'|Out-Null;Start-Sleep -Seconds 2
 Send-Game 'load FC_QA_LightFill'|Out-Null;Start-Sleep -Seconds 7
 for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
 Save-Eyes 'beam-soft-reload'|Out-Null
}
Send-XR 'spectator off';Start-Sleep -Seconds 1
$a=Get-Addon
Assert-Equal $a.wristLight.fillAllocated 3 'Light pool unchanged'
Assert-Equal $a.wristLight.beamVisible $true 'Beam visible'
$a.wristLight|ConvertTo-Json|Set-Content "$script:Repo\work\beam-$tag-metrics.json"
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Milliseconds 500
Save-Eyes "beam-$tag-off"|Out-Null
Assert-Equal (Get-Addon).wristLight.fillActive 0 'Light off'
Write-Output "PASS $tag tunnel and spectator captures"
