# The original Prospector table, under the normal pool profile and collision filters.
. "$PSScriptRoot/pool-equipment-helpers.ps1"
Load-PoolEquipment
$manifest=Get-Content "$script:Repo/work/pool-equipment/equipment-manifest.json" -Raw | ConvertFrom-Json
$origin=$manifest.table_master_position
$yaw=$manifest.table_master_rotation_degrees[2]*[Math]::PI/180
foreach($item in ($manifest.placements | Where-Object kind -in 'chalk','return_tray')){
 $id='{0:X6}' -f $item.id
 foreach($i in 0..2){
  $axis=@('X','Y','Z')[$i]
  $v=Get-Native ('Call ({{ref item}} => item.GetPos {0}) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "{1}")' -f $axis,$id)
  Assert-Equal ([Math]::Abs($v-$item.world[$i]) -lt 1.5) $true "$id on scoreboard shelf, $axis"
 }
}
# Sample between balls and clear of the rack. A short downward segment ends
# below the felt but above the floor. A hit proves the table blocks this ray.
foreach($point in @(@(32,8),@(65,62),@(119,10),@(-119,10),@(54,-61))){
 $x=$origin[0]+$point[0]*[Math]::Cos($yaw)+$point[1]*[Math]::Sin($yaw)
 $y=$origin[1]-$point[0]*[Math]::Sin($yaw)+$point[1]*[Math]::Cos($yaw)
 $distance=Get-Native ("GetP2PRayCastRange {0:F3} {1:F3} {2:F3} {0:F3} {1:F3} {3:F3} 6" -f $x,$y,($origin[2]+55),($origin[2]+12))
 Write-Output "Table local $point native ray range $distance"
 Assert-Equal ([Math]::Abs(($distance+12) - $(if($point[0] -eq 32){23.86}else{28.50})) -lt 2) $true "Felt or rail blocks the ray at $point"
}

# Start in the clear west aisle and approach with the normal locomotion stick.
Send-XR @('input clear','head pose 0 1.1 0 0 0 0')
Send-Game @('player.SetPos X 81','player.SetPos Y -145','player.SetPos Z 3457','player.SetAngle Z 0','CloseAllMenus') | Out-Null
Start-Sleep -Milliseconds 700
Ensure-PoolGameplay
$x0=Get-Native 'player.GetPos X'
try {
 Send-XR @('stick l .8 0')
 Start-Sleep -Milliseconds 2300
 $x1=Get-Native 'player.GetPos X'
 Start-Sleep -Milliseconds 900
 $x2=Get-Native 'player.GetPos X'
 $y2=Get-Native 'player.GetPos Y'
} finally { Send-XR @('stick l center') }
Write-Output "Approach from $x0 to $x1 then $x2 at Y=$y2"
Assert-Equal ($x1 -gt $x0+10) $true 'Player actually walked toward the rail'
Assert-Equal ($x2 -lt 144 -and $x2 -gt 105 -and [Math]::Abs($x2-$x1) -lt 4 -and [Math]::Abs($y2+145) -lt 14) $true 'Continued stick input stops against the table'
