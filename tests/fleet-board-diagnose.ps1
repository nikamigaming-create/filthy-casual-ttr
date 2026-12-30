. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Native_Verified'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Park-Hands
$manifest=Get-Content "$script:Repo\work\base-native-verified.json" -Raw|ConvertFrom-Json
$v=$manifest.vehicles|Where-Object id -eq '014CF3'
$ground=Get-Native 'GetTerrainHeight -54000 -81000'
Get-Native ('Call (CompileScript "FCReadyPlace.txt") (StringToRef "'+$v.ref+'") (-54000) (-81000) ('+($ground+20)+') (180)')|Out-Null
Send-Game @('player.SetPos X -54350','player.SetPos Y -81000',"player.SetPos Z $($ground+10)",'player.SetAngle Z 90','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
foreach($height in 0,-.5,.5,-1,1){
 Send-Game ('sc_target '+$v.ref)|Out-Null;$target=Get-Content "$script:Session\target-probe.json" -Raw|ConvertFrom-Json
 $a=Get-Addon;$p=$target.tracking;$x=$p[0];$y=$p[1]-(1.15+$a.heightOffset)+$height;$z=$p[2]+.25
 $yaw=[Math]::Atan2(-$x,-$z)*180/[Math]::PI;$pitch=[Math]::Atan2($y,[Math]::Sqrt($x*$x+$z*$z))*180/[Math]::PI
 Send-XR @('hand r aimtrim -40 0',"head to 0 1.1 0 $yaw 0 0 900","hand r grip pose 0 1.15 -.25 $yaw $($pitch+40) 0")
 Start-Sleep -Seconds 1
 Save-Eyes ("board-bradley-$height")|Out-Null
 Write-Output ($target|ConvertTo-Json -Compress);Write-Output ((Get-Addon)|ConvertTo-Json -Depth 5 -Compress)
 Send-XR 'btn a press 180';Start-Sleep -Seconds 1
 $probe=Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json;Write-Output ($probe|ConvertTo-Json -Compress)
 if($probe.driving -eq 3){Save-Eyes 'board-bradley-entered'|Out-Null;break}
}
