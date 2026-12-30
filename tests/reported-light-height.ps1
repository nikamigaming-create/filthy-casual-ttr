$ErrorActionPreference='Stop'
. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0')|Out-Null
function Click {Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
function Down {Send-XR 'stick r 0 -1';Start-Sleep -Milliseconds 140;Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 180}
Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 400
Click
Assert-Equal (Get-Addon).settingsPage 1 'Height page opens through normal settings input'
Down;Click
$a=Get-Addon
Assert-Equal ([Math]::Abs($a.physicalHeight-1.1) -lt .005) $true 'Calibration measures unshifted seated height'
Assert-Equal ([Math]::Abs($a.heightOffset-.55) -lt .005) $true 'Stable seated calibration sets 1.65m target'
Send-XR 'head height 0.1';Start-Sleep -Milliseconds 160;Click
Assert-Equal ([Math]::Abs((Get-Addon).heightOffset-.55) -lt .005) $true 'Invalid tracking height cannot overwrite calibration'
Send-XR 'head height 1.1';Start-Sleep -Seconds 1
Click
Assert-Equal ([Math]::Abs((Get-Addon).heightOffset-.55) -lt .005) $true 'Repeated calibration does not compound offset'
Send-XR @('hand l grip pose -0.25 1 -0.4 0 0 0','hand r grip pose 0.25 1 -0.4 0 0 0','head pose 0 1.1 0 0 -45 0')
Save-Eyes 'report-height-calibrated'|Out-Host
Down;Click
Assert-Equal (Get-Addon).heightOffset 0 'Height reset restores original reference origin'
Send-XR 'btn b press 140';Start-Sleep -Milliseconds 250;Send-XR 'btn b press 140';Start-Sleep -Milliseconds 350
Send-Game @('coc SLGoodspringsCaveINT','TogglePipBoyLight 0')|Out-Null;Start-Sleep -Seconds 7
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0')|Out-Null
Send-XR @('head pose 0 1.1 0 0 -8 0','hand l grip pose -0.22 0.95 -0.46 0 10 0','hand r grip pose 0.25 0.7 -0.25 0 25 0')
Start-Sleep -Seconds 1
Save-Eyes 'report-light-off'|Out-Host
Send-Game 'TogglePipBoyLight 1'|Out-Null;Start-Sleep -Seconds 2
$a=Get-Addon
Assert-Equal ($a.wristLight.projectedDraws -gt 0) $true 'Flashlight relighting draws in native game'
Assert-Equal $a.wristLight.projectedFailures 0 'Projected flashlight reports no rendering failures'
Save-Eyes 'report-light-on'|Out-Host
Send-XR @('head to 0.12 1.1 0 25 -8 0 1200','hand l to grip -0.15 0.95 -0.5 25 0 0 1200')
Start-Sleep -Seconds 2
Save-Eyes 'report-light-turn'|Out-Host
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Milliseconds 500
Assert-Equal (Get-Addon).wristLight.nativeOn $false 'Native flashlight toggle still switches off'
Write-Output 'PASS pixel-aligned flashlight and guarded seated calibration; physical SteamVR body tracking still needs affected-user confirmation'
