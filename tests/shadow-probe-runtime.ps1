. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).worldLighting.requested 1 'Shadows held on without volumetrics'
$out=Join-Path $script:Repo 'outputs\shadow-probe-current'
New-Item -ItemType Directory -Force $out|Out-Null
Send-XR 'video on'
$gameId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$ready=Join-Path $out 'stereo.ready.json'
if(Test-Path -LiteralPath $ready){Remove-Item -LiteralPath $ready}
$record=Start-Process py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$gameId,'--lossless','--fps',15,'--seconds',25,'--out',"`"$out\stereo.mp4`"") -WindowStyle Hidden -PassThru
try {
 $deadline=[DateTime]::UtcNow.AddSeconds(12)
 while(!(Test-Path -LiteralPath $ready)){if($record.HasExited -or [DateTime]::UtcNow -gt $deadline){throw 'Recorder not ready'};Start-Sleep -Milliseconds 100}
 foreach($mode in 0,1,2,3){
  Send-Game "sc_shadow_probe $mode" | Out-Null
  Start-Sleep -Seconds 5
  Send-Game 'sc_shadow_probe_dump' | Out-Null
  Copy-Item -LiteralPath "$script:Session\shadow-probe.csv" -Destination "$out\probe-$mode.csv" -Force
 }
 if(!$record.WaitForExit(18000)){throw 'Recorder did not finish'}
 if($record.ExitCode -ne 0){throw 'Recording failed'}
 (Get-Addon).worldLighting|ConvertTo-Json|Set-Content "$out\lighting.json"
}finally{Send-Game 'sc_shadow_probe 0' | Out-Null;Send-XR 'video off';if(!$record.HasExited){Stop-Process -Id $record.Id -Force}}
Write-Output 'Captured eight seconds of stationary final-eye pixels without video compression loss.'
