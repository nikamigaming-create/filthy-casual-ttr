. "$PSScriptRoot\runtime-helpers.ps1"
. "$PSScriptRoot\pool-smoke.ps1"
$after=Get-Addon
Assert-Equal $after.heightOffset $script:PoolEntryState.heightOffset 'Pool preserves seated height'
Assert-Equal $after.manualReload $script:PoolEntryState.manualReload 'Pool preserves reload preference'
& "$PSScriptRoot\wheel-fingers.ps1"
Send-Game @('sc_weapons')|Out-Null
Start-Sleep -Milliseconds 350
$a=Get-Addon
$gun=@($a.previews|Where-Object {$_.slot -ne 6})[0]
Touch-Slot $gun.slot 1|Out-Null
Assert-Equal (Get-Native 'player.IsWeaponOut') 1 'Weapon selection still equips after pool'
$mode=(Get-Addon).manualReload
Send-XR @('btn menu press 180');Start-Sleep -Milliseconds 800
Assert-Equal (Get-Addon).manualReload (!$mode) 'Reload toggle works after pool'
Send-XR @('btn menu press 180');Start-Sleep -Milliseconds 800
Assert-Equal (Get-Addon).manualReload $mode 'Reload preference restored after toggle test'
Send-XR @('btn menu down');Start-Sleep -Milliseconds 1200
Send-XR @('btn menu up');Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).heightMenu $true 'Seated settings open after pool'
Send-XR @('btn b press 180');Start-Sleep -Milliseconds 300
Assert-Equal (Get-Addon).heightMenu $false 'Seated settings close after pool'
Save-Eyes 'pool-combined-post-exit'
