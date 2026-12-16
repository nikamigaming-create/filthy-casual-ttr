. "$PSScriptRoot/equipment-device-input.ps1"

function Check-ReloadMode([bool]$manual, [bool]$worn) {
    $view = Page
    Assert-Equal $view.title 'GENERAL SETTINGS' 'Reload is in General'
    Assert-Equal ([bool]$view.onArm) $worn 'General is on the expected Pip-Boy'
    $label = if ($manual) { 'MANUAL' } else { 'AUTOMATIC' }
    Assert-Equal $view.firstValue $label 'General shows the live reload mode'
    $state = Get-Addon
    Assert-Equal $state.manualReloadKnown $true 'The native reload mode is readable'
    Assert-Equal $state.manualReload $manual 'TTR uses the displayed reload mode'
    Assert-Equal (($state.featureMask -band (1 -shl 7)) -ne 0) ($env:FC_RELOAD_QA_CASE -eq 'legacy') 'The reload shortcut keeps its selected state'
}

Send-XR @('input clear','profile touch','head valid on','btn a press 170')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
$initial = Get-Addon
Assert-Equal $initial.manualReloadKnown $true 'The native reload mode was read before opening FILTHY'
$startupLog = @(Get-Content -LiteralPath $script:GameLog | Select-String 'RELOAD preference applied')
if ($env:FC_RELOAD_QA_CASE -in 'legacy','restart') {
    Assert-Equal $initial.manualReload $false 'A saved Automatic preference is applied at startup'
    Assert-Equal ($startupLog.Count -gt 0) $true 'Startup applied the preference before the menu opened'
} else {
    Assert-Equal $startupLog.Count 0 'An untouched installation keeps the native preference'
}

Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650',
          'hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Send-XR 'trigger r .99'
Start-Sleep -Milliseconds 300
for ($i=0; $i -lt 6; $i++) {
    Grip r
    if ((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS') { break }
}
Send-XR 'trigger r 0'
Start-Sleep -Milliseconds 350
Check-ReloadMode $initial.manualReload $true
if ($env:FC_RELOAD_QA_CASE -in 'legacy','restart') { return }
Choose 'Reload mode'
Check-ReloadMode (!$initial.manualReload) $true
Send-Game 'sc_reload' | Out-Null
Check-ReloadMode (!$initial.manualReload) $true

Send-XR 'trigger l .96'
Start-Sleep -Milliseconds 190
Send-XR 'trigger l 0'
Start-Sleep -Milliseconds 850
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'The full-size paused Pip-Boy opens to Items'
Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 720'
Start-Sleep -Milliseconds 950
Category r
Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/MM_MainRect/visible"') 1 'The next paused tab shows stock Data'
Category r
Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/RobCoEyebotWrist/Settings/visible"') 1 'FILTHY is visible on the paused Data surface'
Check-ReloadMode (!$initial.manualReload) $false
Choose 'Reload mode'
Check-ReloadMode $initial.manualReload $false
Push 1 0
Check-ReloadMode $false $false
Category l
Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'Stock Data returns when leaving FILTHY'
Category r
Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'FILTHY reopens on the paused Data surface'
Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/RobCoEyebotWrist/Settings/visible"') 1 'Reopening shows the settings again'
Check-ReloadMode $false $false

$qaPluginDir = 'D:\TTWVR\MO2\mods\Filthy Casual Dependency QA\NVSE\Plugins'
$overwritePluginDir = 'D:\TTWVR\MO2\overwrite\NVSE\Plugins'
$saved = foreach ($dir in $qaPluginDir,$overwritePluginDir) {
    $path = Join-Path $dir 'SeatedControls.ini'
    if (Test-Path -LiteralPath $path) {
        Select-String -LiteralPath $path -Pattern '^ReloadPreference=Automatic\s*$'
    }
}
Assert-Equal (@($saved).Count -gt 0) $true 'The selected mode is saved in the active INI'
