$ErrorActionPreference='Stop'
Start-Sleep -Seconds 10
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -8 0','btn a press 180')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 5
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('coc SLGoodspringsCaveINT','player.SetWeaponOut 0','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 9
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetGhost 1')|Out-Null
Send-XR @('hand l to grip -0.22 0.95 -0.46 0 10 0 1200','hand r to grip 0.25 0.7 -0.25 0 25 0 1200')
Start-Sleep -Seconds 3
Save-Eyes 'light-fill-off'|Out-Null
Send-Game 'TogglePipBoyLight 1'|Out-Null;Start-Sleep -Seconds 3
$a=Get-Addon
Assert-Equal $a.wristLight.fillSupported $true 'Exact native light ABI verified'
Assert-Equal $a.wristLight.fillAllocated 3 'Bounded three-light pool'
Assert-Equal ($a.wristLight.fillActive -gt 0) $true 'Surface fill lights active'
Save-Eyes 'light-fill-on'|Out-Null
Send-XR 'video on'
$id=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$out="$script:Repo\evidence\light-fill-motion.mp4"
$record=Start-Process -FilePath py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$id,'--seconds',24,'--out',"`"$out`"") -WindowStyle Hidden -PassThru
Start-Sleep -Seconds 2
foreach($yaw in @(-35,0,35,0)){
 Send-XR "hand l to grip -0.22 0.95 -0.46 0 $yaw 0 1800"
 Start-Sleep -Seconds 3
 Save-Eyes "light-fill-yaw-$yaw"|Out-Null
}
if(!$record.WaitForExit(12000)){throw 'Bounded recorder did not finish'}
Send-XR 'video off'
$a=Get-Addon;$a|ConvertTo-Json -Depth 16|Set-Content "$script:Repo\evidence\light-fill-state.json"
Assert-Equal $a.wristLight.fillAllocated 3 'Light pool does not grow during sweeps'
Assert-Equal ($a.wristLight.lightCpuMeanUs -lt 1000) $true 'Lighting CPU mean under 1 ms in this run'
Send-Game 'save FC_QA_LightFill'|Out-Null;Start-Sleep -Seconds 2
Send-Game 'load FC_QA_LightFill'|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 120';Start-Sleep -Milliseconds 400}
$a=Get-Addon
Assert-Equal $a.wristLight.fillAllocated 3 'Reload reuses bounded light pool'
Assert-Equal ($a.wristLight.fillActive -gt 0) $true 'Fill reconnects after reload'
Save-Eyes 'light-fill-reload'|Out-Null
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).wristLight.fillActive 0 'All fill lights turn off'
Save-Eyes 'light-fill-final-off'|Out-Null
Write-Output 'PASS bounded surface fill, sweep, lifecycle and CPU budget'
