. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'outputs\pool-equipment'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Pool - Equipment Development\NVSE\Plugins\FilthyCasualPool.dll'
$e=Get-PoolEquipment;$bw=$e.items[8].world;$y=if($bw[1] -gt -168){[Math]::Max($bw[1]+70,-15)}else{[Math]::Min($bw[1]-70,-321)}
Send-Game @(("player.SetPos X {0:F4}" -f $bw[0]),("player.SetPos Y {0:F4}" -f $y),'player.SetPos Z 3457')|Out-Null
Send-XR @('head to 0 .65 -.35 0 -25 0 900','hand r to grip .20 .4 -.20 0 30 0 900','hand l to grip -.20 .35 -.30 0 40 -75 900')
Start-Sleep -Milliseconds 1100
Face-PoolItem 8
$e=Get-PoolEquipment;$a=Get-Addon;$ball=$e.items[8].tracking;$dx=$ball[0]-$a.nativeHeadTracking[0];$dz=$ball[2]-$a.nativeHeadTracking[2];$n=[Math]::Sqrt($dx*$dx+$dz*$dz);$axis=@(($dx/$n*.9928),-.12,($dz/$n*.9928));Pool-Look $ball 700
for($i=0;$i -lt 7;$i++){
 $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" align --hand R --axis $axis[0] $axis[1] $axis[2] --max-angle 35)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Align failed'};if($fit.axis_error_degrees -lt 1){break}
 $p=$fit.keep_position;$r=$fit.target_ypr
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 450" -f $p[0],$p[1],$p[2],$r[0],$r[1],$r[2]));Start-Sleep -Milliseconds 570
}
$target=@(($ball[0]-.12*$axis[0]),($ball[1]-.12*$axis[1]),($ball[2]-.12*$axis[2]))
for($i=0;$i -lt 14;$i++){
 $fit=(& python "$PSScriptRoot\pool-equipment-pose.py" place --hand R --tip $target[0] $target[1] $target[2] --max-step .14 --gain .75)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Place failed'};Write-Output "Address $($fit.tip_error_m)";if($fit.tip_error_m -lt .025){break}
 $p=$fit.target_pos;$r=$fit.keep_ypr
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 450" -f $p[0],$p[1],$p[2],$r[0],$r[1],$r[2]));Start-Sleep -Milliseconds 570
}
Save-Eyes 'pool-player-longrail-address'
Assert-Equal ($fit.tip_error_m -lt .04) $true 'Native cue reaches the current match ball from outside the rail'
$bridge=@(($ball[0]-.85*$axis[0]-.02),($ball[1]-.85*$axis[1]-.015),($ball[2]-.85*$axis[2]))
# Keep the open left hand clear of the physical cue during this shot.
$before=(Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json).shots
$script:events.Clear();Start-Take 'player-real-equipment-clear' 30
try{
 Mark 'Your shot against Sunny';Start-Sleep -Seconds 2
 $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$p=$s.handR.pos;$r=$s.handR.ypr
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 850" -f ($p[0]-.15*$axis[0]),($p[1]-.15*$axis[1]),($p[2]-.15*$axis[2]),$r[0],$r[1],$r[2]));Start-Sleep -Milliseconds 1100
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 180" -f ($p[0]+.10*$axis[0]),($p[1]+.10*$axis[1]),($p[2]+.10*$axis[2]),$r[0],$r[1],$r[2]));Start-Sleep -Seconds 3
 $m=Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json
 Assert-Equal ($m.shots -eq $before+1) $true 'Player hits the next shot in the same native Sunny match'
 Mark 'Watch the balls roll';Start-Sleep -Seconds 4;Finish-Take
}finally{Stop-Take}

