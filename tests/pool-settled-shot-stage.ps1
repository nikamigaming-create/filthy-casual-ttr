. "$PSScriptRoot\pool-equipment-helpers.ps1"
Send-XR @('grip r 0');if((Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') -eq 1){Send-XR @('btn b press 180');Start-Sleep -Milliseconds 500}
Ensure-PoolGameplay
$source=Get-Content "$PSScriptRoot\pool-native-physical-shot.ps1" -Raw
$source=$source.Substring(0,$source.IndexOf('Send-Game @(''PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1'')'))
$source=$source.Replace('if(!$script:PoolSessionReady){Load-ReadyPool}','').Replace('$PSScriptRoot',$PSScriptRoot).Replace('.25 .65 -.15','.20 .65 -.45').Replace('-.30*$f','-.10*$f').Replace('{5:F3} 180','{5:F3} 70')
Invoke-Expression $source
Send-Game @('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1','player.SetPos X 208','player.SetPos Y -305','player.SetPos Z 3457')|Out-Null
Send-XR @('head to .10 .65 -.20 0 -30 0 900','hand r to grip .20 .3 -.25 0 40 0 900','hand l to grip -.20 .2 -.25 0 45 -60 900')
Start-Sleep -Seconds 2
Face-PoolItem 8
$e=Get-PoolEquipment;$a=Get-Addon;$ball=$e.items[8].tracking
$t=Get-Content "$script:Session\pool-tracking.json" -Raw|ConvertFrom-Json;$axis=$t.forward
$axis=@(($axis[0]*.9928),-.12,($axis[2]*.9928))
Pool-Look $ball 700
for($i=0;$i -lt 8;$i++){
 $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" align --hand R --axis $axis[0] $axis[1] $axis[2] --max-angle 35)|ConvertFrom-Json
 if($fit.axis_error_degrees -lt .5){break};$p=$fit.keep_position;$r=$fit.target_ypr
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 450" -f $p[0],$p[1],$p[2],$r[0],$r[1],$r[2]));Start-Sleep -Milliseconds 600
}
$e=Get-PoolEquipment;$ball=$e.items[8].tracking;$target=@(($ball[0]-.15*$axis[0]),($ball[1]-.15*$axis[1]),($ball[2]-.15*$axis[2]))
for($i=0;$i -lt 18;$i++){
 $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" place --hand R --tip $target[0] $target[1] $target[2] --max-step .10 --gain .65)|ConvertFrom-Json
 Write-Output "SETTLED TIP $($fit.tip_error_m)";if($fit.tip_error_m -lt .007){break}
 $p=$fit.target_pos;$r=$fit.keep_ypr
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 500" -f $p[0],$p[1],$p[2],$r[0],$r[1],$r[2]));Start-Sleep -Milliseconds 650
}
Assert-Equal ($fit.tip_error_m -lt .012) $true 'Visible native cue reaches the intended address'
Get-Addon|Out-Null;Save-Eyes 'pool-settled-shot-address'
Write-Output 'READY FOR CONTACT TRACE'

