. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game 'load FC_QA_Tack_Modular'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 180';Start-Sleep -Milliseconds 400}
Park-Hands
$animal='(player.AuxVarGetRef "_FC_TackAnimals_v1" 0)';$item='(GetFormFromMod "Filthy Casual Bighorner Tack.esp" "000800")'
$id=('{0:X8}' -f [int32](Get-Native ('Call (CompileScript "FCTackQuery.txt") '+$animal+' '+$item+' 3')))
Send-Game @('tgm','tcai',"$id.SetAV Health 10000","$id.SetRestrained 1","$id.PlayGroup Idle 1",'set GameHour to 10')|Out-Null
function Frame-Animal {
 Send-Game @("player.MoveTo $id 115 40 0",'player.SetAngle Z 250')|Out-Null;Start-Sleep -Milliseconds 700
 $t=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
 Assert-Equal $t.ref ([Convert]::ToInt64($id,16)) 'Final capture is the equipped actor'
 Assert-Equal ($t.models -join ',') 'True,False,False,True,True' 'Final nine-piece armor, saddle and supported bags loaded'
 $p=$t.center;$yaw=[Math]::Atan2(-$p[0],.8-$p[2])*180/[Math]::PI
 Send-XR ("head pose 0 1.1 0.8 {0:F4} -10 0" -f $yaw);Start-Sleep -Milliseconds 400
}
Frame-Animal;Save-Eyes 'armor-final-supported'|Out-Host
# Gentle walk with an explicit native velocity stop keeps the subject in the observer's frame.
$film="$script:Repo\work\bighorner\armor-motion.mp4"
Send-XR 'video on';$state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
$rec=Start-Process -FilePath 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @("$PSScriptRoot\record-eyes.py",'--pid',$state.pid,'--out',$film,'--seconds',8,'--fps',30) -WindowStyle Hidden -PassThru
try {
 Start-Sleep -Seconds 1;Send-Game "$id.PlayGroup Forward 1"|Out-Null
 Start-Sleep -Milliseconds 500
 Send-Game @("$id.PlayGroup Idle 1","$id.SetActorVelocity X 0","$id.SetActorVelocity Y 0")|Out-Null
 if(!$rec.WaitForExit(9000)){throw 'Bounded armor capture failed to finish'}
 if($rec.ExitCode -ne 0){throw 'Armor capture failed'}
}finally{Send-XR 'video off';if(!$rec.HasExited){Stop-Process -Id $rec.Id -Force}}
Frame-Animal
$t=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
$a=Get-Addon;$xr=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$target=$t.bagPoints[1];$q=@()
for($i=0;$i -lt 3;$i++){$q+=($xr.handR.pos[$i]+$target[$i]-$a.nativeGripTracking[1][$i])}
Send-XR ("hand r to grip {0:F5} {1:F5} {2:F5} 0 0 0 700" -f $q[0],$q[1],$q[2]);Start-Sleep -Milliseconds 900
Send-XR 'btn a press 250';Start-Sleep -Milliseconds 700
Assert-Equal (Get-Addon).menu 1 'Final supported bags open with normal mapped A input'
Save-Eyes 'armor-final-cargo'|Out-Host
Assert-Equal (Get-Native ('Call (CompileScript "FCTackCargo.txt") '+$animal)) 37 'Saved cargo remains available after a full process restart'
Write-Output 'PASS final asset and controller-access check; motion capture requires visual review.'
