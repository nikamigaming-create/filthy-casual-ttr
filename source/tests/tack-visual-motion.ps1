. "$PSScriptRoot\tack-modular-qa.ps1"
Gear 1 3 1
Send-Game @("$id.SetRestrained 1","$id.SetAngle Z 0","$id.PlayGroup Idle 1","player.MoveTo $id 0 650 0",'player.SetAngle Z 180')|Out-Null
Start-Sleep -Milliseconds 900
$r=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json;$p=$r.center
$yaw=[Math]::Atan2(-$p[0],-$p[2])*180/[Math]::PI
Send-XR ("head pose 0 1.1 0 {0:F4} -3 0" -f $yaw);Park-Hands
$film="$script:Repo\work\bighorner\armor-motion.mp4"
Send-XR 'video on';$state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
$rec=Start-Process -FilePath 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @("$PSScriptRoot\record-eyes.py",'--pid',$state.pid,'--out',$film,'--seconds',10,'--fps',30) -WindowStyle Hidden -PassThru
try {
 Start-Sleep -Seconds 2;Send-Game "$id.PlayGroup Forward 1"|Out-Null
 Start-Sleep -Seconds 2;Send-Game "$id.PlayGroup FastForward 1"|Out-Null
 Start-Sleep -Milliseconds 250;Send-Game @("$id.PlayGroup Idle 1","$id.SetActorVelocity X 0","$id.SetActorVelocity Y 0")|Out-Null
 if(!$rec.WaitForExit(8000)){throw 'Bounded recorder did not complete'}
 if($rec.ExitCode -ne 0){throw 'Recorder failed'}
 Aim-Tack;Save-Eyes 'armor-final-combined'|Out-Host
} finally {Send-XR 'video off';if(!$rec.HasExited){Stop-Process -Id $rec.Id -Force}}
