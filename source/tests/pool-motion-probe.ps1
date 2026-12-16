. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
Write-Output 'LIVE INSPECTION READY'
for($window=0;$window -lt 6;$window++){Start-Sleep -Seconds 30}
