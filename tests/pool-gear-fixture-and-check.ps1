. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
Send-Game @('player.MoveTo 00104E85 100 0 0','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('expr SunnyRef.Activate player')|Out-Null
Start-Sleep -Seconds 6
$a=Get-Addon;Pool-Look $a.speakerTracking 600
Send-XR @('btn a press 200')
$limit=[DateTime]::UtcNow.AddSeconds(15)
do{Start-Sleep -Milliseconds 150;$active=Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$active -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $active 1 'Native dialogue finishes before the equipment fixture'
Send-XR @('btn b press 200')
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Cancel before Sunny starts a stroke'
Assert-Equal (Get-Native 'MenuMode') 0 'Fixture is normal gameplay'
Send-Game @('player.MoveTo 00107D7B 150 -50 -24')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('save FC_QA_PoolGear_v4')|Out-Null
$script:PoolSessionReady=$true
$failures=@()
try{. "$PSScriptRoot\pool-props-acceptance.ps1"}catch{$failures+=$_.Exception.Message;Write-Output ("PROPS FAILED: "+$_.Exception.Message)}
try{. "$PSScriptRoot\pool-native-physical-shot.ps1"}catch{$failures+=$_.Exception.Message;Write-Output ("SHOT FAILED: "+$_.Exception.Message)}
if($failures.Count){throw ($failures -join "; ")}
