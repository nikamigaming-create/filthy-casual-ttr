. "$PSScriptRoot\tack-fit-qa.ps1"
$film="$script:Repo\work\bighorner\fit-motion.mp4"
Send-XR 'video on';$state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
$rec=Start-Process -FilePath 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @("$PSScriptRoot\record-eyes.py",'--pid',$state.pid,'--out',$film,'--seconds',14,'--fps',30) -WindowStyle Hidden -PassThru
try {
 Start-Sleep -Seconds 2
 Send-Game "$id.PlayGroup Forward 1"|Out-Null
 Start-Sleep -Seconds 3;Save-Eyes 'tack-walk-fit'|Out-Host
 Send-Game "$id.PlayGroup FastForward 1"|Out-Null
 Start-Sleep -Seconds 3;Save-Eyes 'tack-run-fit'|Out-Host
 Send-Game "$id.PlayGroup Idle 1"|Out-Null
 if(!$rec.WaitForExit(8000)){throw 'Bounded saddle recorder did not complete'}
 $snap=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
 Assert-Equal ($snap.models -join ',') 'True,False,False,False' 'Saddle remains the only attached set after gait changes'
} finally {Send-XR 'video off';if(!$rec.HasExited){Stop-Process -Id $rec.Id -Force}}
