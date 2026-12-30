. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -12 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave' | Out-Null
Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
# Use the actual quest actor and her native AI. No save is written and no actor
# transform is animated by the harness. Moving her once only stages the check.
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0','player.SetAngle Z 0') | Out-Null
$a=Get-Addon
$dx=$a.nativeGripPoints[1][0]-$a.nativeGripPoints[0][0]
$dy=$a.nativeGripPoints[1][1]-$a.nativeGripPoints[0][1]
$len=[Math]::Sqrt($dx*$dx+$dy*$dy)
$px=Get-Native "player.GetPos X"
$py=Get-Native "player.GetPos Y"
$pz=Get-Native "player.GetPos Z"
Send-Game ("player.SetPosEx {0:F3} {1:F3} {2:F3}" -f ($px-$dy/$len*450),($py+$dx/$len*450),$pz) | Out-Null
Start-Sleep -Seconds 2
$ox=-$dy/$len*160+$dx/$len*20
$oy=$dx/$len*160+$dy/$len*20
Send-Game @(("SunnyRef.MoveTo player {0:F3} {1:F3} 0" -f $ox,$oy),'SunnyRef.SetRestrained 1') | Out-Null
Start-Sleep -Seconds 4
Assert-Equal (Get-Addon).worldLighting.requested 1 'People test uses shadows without volumetrics'
$out=Join-Path $script:Repo 'outputs\shadow-people-current'
New-Item -ItemType Directory -Force $out | Out-Null
$before=@(Get-Native 'SunnyRef.GetPos X';Get-Native 'SunnyRef.GetPos Y';Get-Native 'SunnyRef.GetPos Z')
Send-XR 'video on'
$gameId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$ready=Join-Path $out 'stereo.ready.json'
if(Test-Path -LiteralPath $ready){Remove-Item -LiteralPath $ready}
$record=Start-Process py.exe -ArgumentList @('-3.11',"`"$script:Repo\tests\record-eyes.py`"",'--pid',$gameId,'--seconds',20,'--out',"`"$out\stereo.mp4`"") -WindowStyle Hidden -PassThru
try {
 $deadline=[DateTime]::UtcNow.AddSeconds(12)
 while(!(Test-Path -LiteralPath $ready)){if($record.HasExited -or [DateTime]::UtcNow -gt $deadline){throw 'Recorder not ready'};Start-Sleep -Milliseconds 100}
 Start-Sleep -Seconds 5
 Send-Game @('SunnyRef.SetRestrained 0','SunnyRef.EVP') | Out-Null
 Start-Sleep -Seconds 8
 $after=@(Get-Native 'SunnyRef.GetPos X';Get-Native 'SunnyRef.GetPos Y';Get-Native 'SunnyRef.GetPos Z')
 if(!$record.WaitForExit(12000)){throw 'Recorder did not finish'}
 if($record.ExitCode -ne 0){throw 'Recording failed'}
 $a=Get-Addon
 Assert-Equal $a.worldLighting.failures 0 'People capture has no renderer failures'
 @{before=$before;after=$after;lighting=$a.worldLighting} | ConvertTo-Json -Depth 5 | Set-Content "$out\state.json"
} finally {
 Send-XR 'video off'
 Send-Game 'SunnyRef.SetRestrained 0' | Out-Null
 if(!$record.HasExited){Stop-Process -Id $record.Id -Force}
}
Write-Output 'Captured native Sunny idle and AI movement. Visual shadow review is still required.'
