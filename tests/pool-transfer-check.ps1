. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
Send-Game @('CloseAllMenus')|Out-Null
try { & "$PSScriptRoot\pool-cue-hand-transfer.ps1" } finally { try { Save-Eyes 'pool-transfer-final'|Out-Host } catch { Write-Warning $_ } }
