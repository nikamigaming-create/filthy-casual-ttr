. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Native_Cleaned'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 400}
Park-Hands
$m=Get-Content "$script:Repo\work\base-native-cleaned.json" -Raw|ConvertFrom-Json
$door=$m.headquartersDoor.ref
Get-Native ('Call (CompileScript "FCReadyPlaceStatic.txt") (StringToRef "'+$door+'") (-54000) (-78300) (5400) (90)')|Out-Null
Send-Game @('player.SetPos X -53880','player.SetPos Y -78300','player.SetPos Z 5324')|Out-Null
Start-Sleep -Seconds 1
Send-Game ('sc_target '+$door)|Out-Null
$p=(Get-Content "$script:Session\target-probe.json" -Raw|ConvertFrom-Json).tracking
$h=(Get-Addon).heightOffset;$dx=$p[0];$dy=$p[1]-(1.15+$h);$dz=$p[2]+.25
$yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI;$pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
Send-XR "head pose 0 1.1 0 $yaw -5 0"
$outside=Get-Native 'player.GetParentCell'
foreach($trim in @(0,20,40,60,-20,-40,-60)){
 Send-XR @('hand r aimtrim -40 0',"hand r grip pose 0 1.15 -.25 $yaw $($pitch+$trim) 0")
 Start-Sleep -Milliseconds 450
 Write-Output "Pose offset=$trim crosshair=$(Get-Native 'GetCrosshairRefEx')"
 Send-XR 'btn a press 150';Start-Sleep -Milliseconds 800
 if((Get-Native 'player.GetParentCell') -ne $outside){Write-Output "Native A entered at grip offset=$trim";Save-Eyes 'hq-input-proof'|Out-Host;return}
}
Save-Eyes 'hq-input-no-entry'|Out-Host
Write-Output 'No entry across bounded native grip/aim poses; no save altered.'
