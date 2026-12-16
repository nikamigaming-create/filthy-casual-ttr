. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
$base='Filthy Casual Pool Equipment.esp'
foreach($id in '917','918','919'){
 Assert-Equal ((Get-Native "(GetFormFromMod `"$base`" `"000$id`")") -gt 0) $true "Loaded wall or loose tool ref $id"
}
Assert-Equal ((Get-Native 'FCPoolEquipmentRef917.GetPos X') -lt 30) $true 'Board is attached to the partition wall'
Assert-Equal ((Get-Native 'FCPoolEquipmentRef918.GetPos Z') -gt 3498) $true 'Physical eraser stays up on ledge'
Assert-Equal ((Get-Native 'FCPoolEquipmentRef919.GetPos Z') -gt 3498) $true 'White chalk stays up on ledge'
Send-Game @('player.SetPos X 115','player.SetPos Y -169','player.SetPos Z 3457')|Out-Null
Send-XR @('head pose 0 1.1 0 0 -2 0','hand l to grip -.22 .67 -.16 0 40 0 700','hand r to grip .24 .70 -.13 0 40 0 700')
Start-Sleep -Milliseconds 1100
# The verified board transform can be converted from the live equipment fit.
$point=(& python "$PSScriptRoot\pool-board-target.py" 23 -169 3549)|ConvertFrom-Json
Pool-Look $point 900
Save-Eyes 'pool-wall-chalkboard'|Out-Host
