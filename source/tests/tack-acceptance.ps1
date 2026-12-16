. "$PSScriptRoot\bighorner-tack-qa.ps1"
. "$PSScriptRoot\tack-modular-qa.ps1"
Gear 1 3 1
Send-Game @("$id.SetRestrained 1","$id.PlayGroup Idle 1","player.MoveTo $id 120 0 0",'player.SetAngle Z 270')|Out-Null
Aim-Tack;Park-Hands
$film="$script:Repo\work\bighorner\armor-motion.mp4"
Send-XR 'video on';$state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
$rec=Start-Process -FilePath 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @("$PSScriptRoot\record-eyes.py",'--pid',$state.pid,'--out',$film,'--seconds',16,'--fps',30) -WindowStyle Hidden -PassThru
try {
 Start-Sleep -Seconds 2
 Send-Game "$id.PlayGroup Forward 1"|Out-Null
 Start-Sleep -Seconds 4
 Send-Game "$id.PlayGroup FastForward 1"|Out-Null
 Start-Sleep -Seconds 4
 Send-Game "$id.PlayGroup Idle 1"|Out-Null
 if(!$rec.WaitForExit(8000)){throw 'Bounded armor recorder did not complete'}
 if($rec.ExitCode -ne 0){throw 'Armor recorder failed'}
 Save-Eyes 'armor-final-combined'|Out-Host
} finally {Send-XR 'video off';if(!$rec.HasExited){Stop-Process -Id $rec.Id -Force}}
Write-Output 'PASS combined equipment functional acceptance; recorded native gait animation for visual review.'
