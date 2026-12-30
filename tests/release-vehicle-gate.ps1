. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 0 0','btn a press 180')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 6
for ($i=0; $i -lt 4 -and (Get-Addon).menu; ++$i) {
    Send-XR 'btn a press 150'
    Start-Sleep -Milliseconds 350
}
Park-Hands
$state=Get-Addon
Assert-Equal $state.featureMenu $true 'First run shows feature selection'
Assert-Equal $state.featureMask 0 'Every optional feature starts off'
$log='D:\SteamLibrary\steamapps\common\Fallout New Vegas\FilthyCasualVehicles.log'
Assert-Equal (@(Select-String -LiteralPath $log -SimpleMatch 'Vehicle features off; leaving native controls in place').Count -eq 1) $true 'Vehicle plugin leaves native controls alone at startup'

Send-Game 'sc_feature_event 15' | Out-Null
Start-Sleep -Milliseconds 200
Send-Game 'sc_feature_event 24' | Out-Null
Start-Sleep -Milliseconds 450
$state=Get-Addon
Assert-Equal $state.featureMenu $false 'Saving closes feature selection'
$vehicleBits=(1 -shl 15) -bor (1 -shl 16) -bor (1 -shl 17)
Assert-Equal ($state.featureMask -band $vehicleBits) (1 -shl 15) 'Driving can be enabled independently'
Assert-Equal @(Select-String -LiteralPath $log -SimpleMatch 'Vehicle bridge ready').Count 0 'Vehicle hook activation waits for restart'
