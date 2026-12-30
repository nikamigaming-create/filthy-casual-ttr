. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -12 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null
Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 3
$a=Get-Addon
Assert-Equal $a.heightMenu $false 'Scene evidence has no settings overlay'
Assert-Equal $a.worldLighting.requested 1 'Scene check uses shadows without volumetrics'
$out=Join-Path $script:Repo 'outputs\shadow-coverage-current'
New-Item -ItemType Directory -Force $out|Out-Null
Send-XR 'video on'
$gameId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$ready=Join-Path $out 'stereo.ready.json'
if(Test-Path -LiteralPath $ready){Remove-Item -LiteralPath $ready}
$record=Start-Process py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$gameId,'--seconds',30,'--fps',30,'--out',"`"$out\stereo.mp4`"") -WindowStyle Hidden -PassThru
try {
 $deadline=[DateTime]::UtcNow.AddSeconds(12)
 while(!(Test-Path -LiteralPath $ready)){if($record.HasExited -or [DateTime]::UtcNow -gt $deadline){throw 'Recorder not ready'};Start-Sleep -Milliseconds 100}
 Start-Sleep -Seconds 4
 $checks=@()
 foreach($yaw in 0,90,180,270,360){
  Send-XR "head to 0 1.1 0 $yaw -12 0 1800"
  Start-Sleep -Milliseconds 2300
  $a=Get-Addon
  $checks+=@{pid=$gameId;yaw=$yaw;lighting=$a.worldLighting;budget=$a.shadowBudget}
  Assert-Equal $a.worldLighting.overflow 0 "Scene capacity at $yaw degrees"
  Assert-Equal $a.worldLighting.failures 0 "Renderer integrity at $yaw degrees"
  Assert-Equal ($a.shadowBudget.grassBatches -gt 0) $true "Native grass submitted at $yaw degrees"
  Assert-Equal ($a.shadowBudget.gpuLodBatches -gt 0) $true "Native distant GPU geometry submitted at $yaw degrees"
  Save-Eyes "shadow-scene-$yaw"|Out-Null
 }
 $checks|ConvertTo-Json -Depth 5|Set-Content "$script:Repo\work\shadow-scene-runtime.json"
 if(!$record.WaitForExit(15000)){throw 'Recorder did not finish'}
 if($record.ExitCode -ne 0){throw 'Recording failed'}
}finally{Send-XR 'video off';if(!$record.HasExited){Stop-Process -Id $record.Id -Force}}
Write-Output 'Scene coverage captured. Both-eye and temporal visual acceptance require inspection.'
