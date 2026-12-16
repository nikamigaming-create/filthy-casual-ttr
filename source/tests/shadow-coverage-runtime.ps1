. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).worldLighting.requested 1 'Shadows held on without volumetrics'
$out=Join-Path $script:Repo 'outputs\shadow-coverage-current'
New-Item -ItemType Directory -Force $out|Out-Null
$baseline=(Get-Addon).worldLighting
$baseline | ConvertTo-Json | Set-Content "$out\baseline.json"
Send-XR 'video on'
$gameId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$ready=Join-Path $out 'stereo.ready.json'
if(Test-Path -LiteralPath $ready){Remove-Item -LiteralPath $ready}
$record=Start-Process py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$gameId,'--seconds',34,'--out',"`"$out\stereo.mp4`"") -WindowStyle Hidden -PassThru
try {
 $deadline=[DateTime]::UtcNow.AddSeconds(12)
 while(!(Test-Path -LiteralPath $ready)){if($record.HasExited -or [DateTime]::UtcNow -gt $deadline){throw 'Recorder not ready'};Start-Sleep -Milliseconds 100}
 Start-Sleep -Seconds 4
 $checks=@()
 foreach($yaw in 90,180,270,360){
  Send-XR "head to 0 1.1 0 $yaw -8 0 3000"
  Start-Sleep -Seconds 5
  $a=Get-Addon
  Assert-Equal $a.worldLighting.overflow 0 "No caster budget overflow at $yaw degrees"

  $checks+=@{yaw=$yaw;lighting=$a.worldLighting}
 }
 $checks | ConvertTo-Json -Depth 5 | Set-Content "$out\coverage.json"
 if(!$record.WaitForExit(18000)){throw 'Recorder did not finish'}
 if($record.ExitCode -ne 0){throw 'Recording failed'}
 (Get-Addon).worldLighting|ConvertTo-Json|Set-Content "$out\lighting.json"
 Assert-Equal (Get-Addon).worldLighting.failures $baseline.failures 'No additional failures during the complete turn'
}finally{Send-XR 'video off';if(!$record.HasExited){Stop-Process -Id $record.Id -Force}}
Write-Output 'Captured a full 360-degree head turn with shadows continuously enabled. Review both eyes for angular pop-in.'
