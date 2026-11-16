$ErrorActionPreference='Stop'
. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-ReadyPool
Send-Game @('player.SetWeaponOut 0','CloseAllMenus')|Out-Null
Start-Sleep -Seconds 1
try {
 & "$PSScriptRoot\pool-cue-direct-grip.ps1"
} finally {
 try { Save-Eyes 'pool-direct-grip-final'|Out-Host } catch { Write-Warning $_ }
}
