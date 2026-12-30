. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-ReadyPool
$script:PoolSessionReady=$true
$failures=@()
try{. "$PSScriptRoot\pool-props-acceptance.ps1"}catch{$failures+=$_.Exception.Message;Write-Output ("PROPS FAILED: "+$_.Exception.Message)}
try{. "$PSScriptRoot\pool-native-physical-shot.ps1"}catch{$failures+=$_.Exception.Message;Write-Output ("SHOT FAILED: "+$_.Exception.Message)}
if($failures.Count){Write-Output 'INSPECTION WINDOW';for($window=0;$window -lt 3;$window++){Start-Sleep -Seconds 30};throw ($failures -join "; ")}
