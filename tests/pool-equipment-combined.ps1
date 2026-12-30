$ErrorActionPreference='Stop'
. "$PSScriptRoot\pool-equipment-entry.ps1"
$script:PoolSessionReady=$true
$failures=@()
try{. "$PSScriptRoot\pool-props-acceptance.ps1"}catch{$failures+=$_.Exception.Message;Write-Output ("PROPS FAILED: "+$_.Exception.Message)}
try{. "$PSScriptRoot\pool-native-physical-shot.ps1"}catch{$failures+=$_.Exception.Message;Write-Output ("SHOT FAILED: "+$_.Exception.Message)}
if($failures.Count){throw ($failures -join "; ")}
