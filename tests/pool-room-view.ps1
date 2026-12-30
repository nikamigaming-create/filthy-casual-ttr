. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
Send-Game @('player.SetPos X 380','player.SetPos Y -100','player.SetPos Z 3457','CloseAllMenus','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 1
Face-PoolItem 0
$e=Get-PoolEquipment
Pool-Look @($e.items[1].tracking[0],($e.items[1].tracking[1]-.65),$e.items[1].tracking[2]) 700|Out-Null
$storage=Get-Content "$script:Session\pool-storage.json" -Raw|ConvertFrom-Json
Assert-Equal $storage.meshes 15 'All wall rack boards are present in the room'|Out-Host
Save-Eyes 'pool-room-final-rack'|Out-Host
Send-Game @('player.SetPos X 320','player.SetPos Y -168','player.SetPos Z 3457')|Out-Null
Start-Sleep -Milliseconds 700
$e=Get-PoolEquipment;Pool-Look $e.items[8].tracking 700|Out-Null
Save-Eyes 'pool-room-final-table'|Out-Host
