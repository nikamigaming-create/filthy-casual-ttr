. "$PSScriptRoot/equipment-device-input.ps1"

function Trace-Map([string]$transition) {
    if ($env:FC_RC22_TRACE_PIP) {
        $ttr = (Get-Process -Id $gameId).Modules | Where-Object ModuleName -eq 'TTWVR.dll' | Select-Object -First 1
        & python -B $env:FC_RC22_TRACE_PIP $gameId $ttr.BaseAddress.ToInt64().ToString('X') $transition
    }
}

Send-XR @('input clear','profile touch','head pose 0 1.1 0 0 0 0','btn a press 180')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 6
Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
Send-XR @('head pose 0 1.11 0 8 -29 0','hand l to grip -.07 .97 -.45 -12 47 152 950',
          'hand r to grip -.045 .96 -.28 0 -15 0 750')
Start-Sleep -Milliseconds 1150
Trace-Map 'gameplay'

function Toggle-Device {
    Send-XR 'trigger l .96'
    Start-Sleep -Milliseconds 190
    Send-XR 'trigger l 0'
    Start-Sleep -Milliseconds 850
}

Toggle-Device
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'Left trigger opens the stock full-size Pip-Boy'
Trace-Map 'inventory'
Assert-Equal (Get-Native 'IsComponentLoaded "InventoryMenu/GLOW_BRANCH/NVVR_PipboyTabs/FC_TabFilthy"') 1 'The installed FILTHY tab is present on the stock page'
Save-Eyes 'rc22-full-stock' | Out-Host
Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 720'
Start-Sleep -Milliseconds 1100
for ($i=0; $i -lt 4 -and (Get-Native 'GetActiveMenuMode') -ne 1005; $i++) {
    Category
    Trace-Map "category-$i"
}
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'FILTHY owns the full Pip-Boy category'
Assert-Equal (Page).onArm 0 'Full Pip-Boy owns the settings surface'
Assert-Equal (Page).title 'GENERAL SETTINGS' 'Full Pip-Boy renders General'
Save-Eyes 'rc22-full-general' | Out-Host
Choose 'Seated height'
Assert-Equal ((Page).title -like 'SEATED HEIGHT*') $true 'A opens Seated height in the full Pip-Boy'
Save-Eyes 'rc22-full-height' | Out-Host
Button b
Assert-Equal (Page).title 'GENERAL SETTINGS' 'B returns to General'
Category
Assert-Equal (Get-Native 'GetActiveMenuMode') 1003 'The next category is stock Stats'
Trace-Map 'stats'
Send-XR 'hand r to grip -.045 .96 -.28 0 -15 0 650'
Start-Sleep -Milliseconds 850
Toggle-Device
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Left trigger closes the full-size Pip-Boy'
Toggle-Device
Assert-Equal ((Get-Native 'GetActiveMenuMode') -in 1002,1003,1023) $true 'The full-size device can reopen immediately'
Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 720'
Start-Sleep -Milliseconds 900
for ($i=0; $i -lt 4 -and (Get-Native 'GetActiveMenuMode') -ne 1005; $i++) {
    Category
    Trace-Map "reopened-category-$i"
}
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'FILTHY opens again after closing the Pip-Boy'
Category l
Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'Previous category restores the stock Data page'
Assert-Equal (Get-Native 'GetUIFloat "MapMenu/visible"') 1 'The restored stock Data page is visible'
Save-Eyes 'rc22-full-data-return' | Out-Host
Send-XR 'hand r to grip -.045 .96 -.28 0 -15 0 650'
Start-Sleep -Milliseconds 850
Toggle-Device
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Closing the reopened device restores gameplay'
Trace-Map 'gameplay-restored'
