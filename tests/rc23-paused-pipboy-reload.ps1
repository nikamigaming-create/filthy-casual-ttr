. "$PSScriptRoot/equipment-device-input.ps1"

Send-XR @('input clear','profile touch','head valid on','btn a press 170')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650',
          'hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Send-XR 'trigger l .96'
Start-Sleep -Milliseconds 190
Send-XR 'trigger l 0'
Start-Sleep -Milliseconds 850
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'Left trigger opens the paused Pip-Boy to Items'

$tag = 'paused-pipboy-stock-pointer'
try {
    $shot = & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Out "$script:Session/$tag" -Quiet
    Point-Click .88 .905 $shot.Json
    Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Pointing and triggering opens the fourth category from Items'
} finally {
    foreach ($directory in $script:Session, (Join-Path $script:Session 'capture')) {
        foreach ($suffix in '.json','_left.png','_right.png','_sbs.png','-source.json','-source_left.png','-source_right.png','-source_sbs.png') {
            $path = Join-Path $directory ($tag + $suffix)
            if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path }
        }
    }
}

Assert-Equal (Page).title 'GENERAL SETTINGS' 'The paused Pip-Boy shows General'
Assert-Equal (Page).firstValue 'FEATURE OFF' 'A fresh feature selection identifies the disabled switch'
Choose 'Features'
Choose 'Next page'
Choose 'Reload mode switching'
Choose 'Apply changes'
Assert-Equal (Page).title 'GENERAL SETTINGS' 'Applying features returns to General'
Assert-Equal (Page).firstValue 'AUTOMATIC' 'Enabling the feature immediately shows the archive default'
Choose 'Reload mode'
Assert-Equal (Page).firstValue 'MANUAL' 'A switches to manual reload in the paused Pip-Boy'
Choose 'Reload mode'
Assert-Equal (Page).firstValue 'AUTOMATIC' 'A switches back to automatic reload'

Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 720'
Start-Sleep -Milliseconds 800
Category l
Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'The left grip returns to stock Data'
Category r
$dataMode = if ($env:FC_PIPBOY_DATA_HOST -eq '1') { 1023 } else { 1005 }
Assert-Equal (Get-Native 'GetActiveMenuMode') $dataMode 'The right grip opens FILTHY from Data'
if ($dataMode -eq 1023) {
    Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/RobCoEyebotWrist/Settings/visible"') 1 'FILTHY settings are visible on the Data surface'
}
Assert-Equal (Page).firstValue 'AUTOMATIC' 'Reopening FILTHY keeps the selected reload mode'
