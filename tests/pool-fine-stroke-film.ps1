. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'outputs\pool-equipment'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Pool - Equipment Development\NVSE\Plugins\FilthyCasualPool.dll'
$e=Get-PoolEquipment;$ball=$e.items[8].tracking;$axis=$e.items[0].axis
$target=@(($ball[0]-.085*$axis[0]),($ball[1]-.085*$axis[1]),($ball[2]-.085*$axis[2]))
for($i=0;$i -lt 10;$i++){
 $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" place --hand R --tip $target[0] $target[1] $target[2] --max-step .06 --gain .65)|ConvertFrom-Json
 Write-Output "Fine address $($fit.tip_error_m)";if($fit.tip_error_m -lt .012){break}
 $p=$fit.target_pos;$r=$fit.keep_ypr
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 400" -f $p[0],$p[1],$p[2],$r[0],$r[1],$r[2]));Start-Sleep -Milliseconds 550
}
$before=(Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json).shots
$script:events.Clear();Start-Take 'player-real-equipment-final' 22
try{
 Mark 'Your shot against Sunny';Start-Sleep -Seconds 2
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$p=$s.handR.pos;$r=$s.handR.ypr
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 300" -f ($p[0]+.12*$axis[0]),($p[1]+.12*$axis[1]),($p[2]+.12*$axis[2]),$r[0],$r[1],$r[2]))
 Start-Sleep -Seconds 3
 $m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
 Assert-Equal ($m.shots -gt $before) $true 'Actual physical contact advances the same Sunny match'
 Mark 'Balls roll and the match continues';Start-Sleep -Seconds 3;Finish-Take
}finally{Stop-Take}

