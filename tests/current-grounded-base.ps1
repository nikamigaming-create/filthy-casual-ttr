. "$PSScriptRoot\runtime-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
. "$PSScriptRoot\showcase-navigation.ps1"
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Settlements - QA\NVSE\Plugins\SeatedControls.dll'
function Camera([double]$X,[double]$Y,[double]$Z,[double]$TX,[double]$TY,[double]$TZ,[int]$Ms=0){
 $f=Frame;$dx=$X-$f.x;$dy=$Y-$f.y
 $px=($dx*$f.rx+$dy*$f.ry)/$f.u;$py=1.1+($Z-$f.z)/$f.u;$pz=-($dx*$f.fx+$dy*$f.fy)/$f.u
 $dx=$TX-$X;$dy=$TY-$Y;$right=$dx*$f.rx+$dy*$f.ry;$fore=$dx*$f.fx+$dy*$f.fy
 $yaw=[Math]::Atan2(-$right,$fore)*180/[Math]::PI;$pitch=[Math]::Atan2($TZ-$Z,[Math]::Sqrt($dx*$dx+$dy*$dy))*180/[Math]::PI
 $op=if($Ms){'to'}else{'pose'}
 Send-XR ("spectator {0} {1:F5} {2:F5} {3:F5} {4:F4} {5:F4} 0 {6}" -f $op,$px,$py,$pz,$yaw,$pitch,$Ms)
}
Send-XR @('spectator off','capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Clear_Access'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Park-Hands;Send-Game @('set GameHour to 11','player.SetWeaponOut 0')|Out-Null
$manifest=Get-Content "$script:Repo\work\base-clear-access.json" -Raw|ConvertFrom-Json
foreach($v in $manifest.vehicles){
 $z=Get-Native ("GetTerrainHeight {0} {1}" -f $v.x,$v.y)
 Get-Native ('Call (CompileScript "FCReadyPlace.txt") (StringToRef "'+$v.ref+'") ('+$v.x+') ('+$v.y+') ('+$z+') (0)')|Out-Null
 $v.z=$z
}
Start-Sleep -Seconds 2
Send-Game 'save FC_Base_Grounded_Fleet'|Out-Null
$manifest.save='FC_Base_Grounded_Fleet';$manifest|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\base-grounded-fleet.json"
Camera -54000 -81800 7500 -54400 -77700 5400
Start-Sleep -Seconds 2;Save-Eyes 'current-base-aerial-check'|Out-Null
$script:events=[Collections.Generic.List[object]]::new();Start-Take 'current-base-aerial' 65
try{
 Mark 'Outpost and motor pool from above';Start-Sleep -Seconds 3
 Camera -51500 -80800 7200 -54200 -77800 5400 14000;Start-Sleep -Seconds 15
 Mark 'Courtyard and stocked fleet';Camera -50700 -77100 7100 -54300 -77800 5400 16000;Start-Sleep -Seconds 17
 Save-Eyes 'current-base-aerial-east'|Out-Null;Finish-Take
}finally{Stop-Take;Send-XR 'spectator off'}
# Low side views expose wheel/track-to-ground gaps instead of hiding them.
foreach($id in '00EC79','00D802','00E6BC','014CF3'){
 $v=$manifest.vehicles|Where-Object id -eq $id
 Camera ($v.x+550) ($v.y-150) ($v.z+95) $v.x $v.y ($v.z+70)
 Start-Sleep -Seconds 1;Save-Eyes ('current-ground-'+$id)|Out-Null
}
Send-XR 'spectator off'
