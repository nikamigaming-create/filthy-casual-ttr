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
Send-Game 'load FC_Base_Grounded_Fleet'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Park-Hands;Send-Game @('set GameHour to 11','player.SetWeaponOut 0')|Out-Null
$manifest=Get-Content "$script:Repo\work\base-grounded-fleet.json" -Raw|ConvertFrom-Json
for($group=0;$group -lt 2;$group++){
 $script:events=[Collections.Generic.List[object]]::new();Start-Take ('current-grounded-fleet-'+$group) 160
 try{
  foreach($v in @($manifest.vehicles|Select-Object -Skip ($group*13) -First 13)){
   Camera ($v.x+450) ($v.y-530) ($v.z+225) $v.x $v.y ($v.z+85)
   Start-Sleep -Milliseconds 500
   Mark ($v.name+' '+$v.id)
   Camera ($v.x+550) ($v.y-420) ($v.z+190) $v.x $v.y ($v.z+85) 3800
   Start-Sleep -Milliseconds 4100;Save-Eyes ('current-fleet-final-'+$v.id)|Out-Null
  }
  Finish-Take
 }finally{Stop-Take;Send-XR 'spectator off'}
}
