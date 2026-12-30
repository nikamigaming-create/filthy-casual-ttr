Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('coc SLGoodspringsCaveINT','player.SetWeaponOut 0')|Out-Null;Start-Sleep -Seconds 9
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetGhost 1','TogglePipBoyLight 1')|Out-Null
foreach($pitch in @(30,50,70)){
 Send-XR "hand l to grip -0.22 0.95 -0.46 0 $pitch 0 1200";Start-Sleep -Seconds 2
 foreach($mode in @('baseline','enhanced')){
  Send-Game "sc_light_$mode"|Out-Null;Start-Sleep -Seconds 1
  Save-Eyes "light-final-$pitch-$mode"|Out-Null
  $a=Get-Addon;$a.wristLight|ConvertTo-Json|Set-Content "$script:Repo\work\light-final-$pitch-$mode.json"
 }
}
Send-XR @('video on','hand l to grip -0.22 0.95 -0.46 0 50 0 900')
$id=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$record=Start-Process py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$id,'--seconds',18,'--out',"`"$script:Repo\evidence\light-fill-final.mp4`"") -WindowStyle Hidden -PassThru
Start-Sleep -Seconds 2
foreach($yaw in @(-30,30,0)){
 Send-XR "hand l to grip -0.22 0.95 -0.46 $yaw 50 0 2000";Start-Sleep -Seconds 3
}
if(!$record.WaitForExit(12000)){throw 'Recording timeout'};Send-XR 'video off'
Send-Game 'save FC_QA_LightFill'|Out-Null;Start-Sleep -Seconds 2
Send-Game 'load FC_QA_LightFill'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
$a=Get-Addon
Assert-Equal $a.wristLight.fillAllocated 3 'Final pool reused after reload'
Assert-Equal ($a.wristLight.fillActive -gt 0) $true 'Final light restored after reload'
Assert-Equal ($a.wristLight.lightCpuMeanUs -lt 1000) $true 'Final average CPU below 1 ms'
$a.wristLight|ConvertTo-Json|Set-Content "$script:Repo\evidence\light-final-metrics.json"
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).wristLight.fillActive 0 'Final pool disables completely'
Write-Output 'PASS final light comparison, sweep, reload, off and CPU cost'
