. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
# Stage outside the rail, near the butt of the four real cues.
Send-Game @('player.SetPos X 100','player.SetPos Y -245','player.SetPos Z 3457','CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 800
Send-XR @('hand l grip pose -.25 .65 -.2 0 40 0','hand r grip pose .25 .65 -.2 0 40 0','head pose 0 1.1 0 -45 -40 0')
Start-Sleep -Milliseconds 600
$e=Get-PoolEquipment;$cue=$e.items[0]
$target=@(0.,0.,0.);for($j=0;$j -lt 3;$j++){$target[$j]=$cue.tip[$j]-$cue.axis[$j]*92/70}
Pool-Look $target
Pool-Palm 1 $target 900 @(-45,35,0)
Save-Eyes 'pool-cue-before-grab'
Send-XR @('grip r 1')
Start-Sleep -Milliseconds 900
$e=Get-PoolEquipment;$e|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\pool-equipment\cue-picked.json"
Get-Addon|ConvertTo-Json -Depth 14|Set-Content "$script:Repo\work\pool-equipment\cue-picked-addon.json"
Save-Eyes 'pool-cue-picked'
Assert-Equal $e.items[0].held 2 'Native right hand picks up the real cue at its butt'
$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
Send-XR @(("hand r to grip {0:F4} {1:F4} {2:F4} -35 45 0 1500" -f ($s.handR.pos[0]-.15),($s.handR.pos[1]+.18),($s.handR.pos[2]+.15)))
Start-Sleep -Milliseconds 1700
Save-Eyes 'pool-cue-raised'
Assert-Equal (Get-PoolEquipment).items[0].held 2 'Cue remains in native grip through translation and rotation'
Send-XR @('grip r 0')
Start-Sleep -Seconds 2
Assert-Equal (Get-PoolEquipment).items[0].held 0 'Native grip release drops the cue'
Save-Eyes 'pool-cue-dropped'
