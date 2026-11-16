. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -15 0','btn a press 180')
Send-Game @('load FC_RobCo_Fort_Showcase')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 120');Start-Sleep -Milliseconds 400}
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','ResetQuest J3XRadioMenu','StartQuest J3XRadioMenu')|Out-Null;Start-Sleep -Seconds 2
Send-XR @('btn b press 120');Start-Sleep -Milliseconds 500
Send-Game @('set aaaWFBuildGround to 0','set aaaWFBuildCat to 6')|Out-Null
Get-Native 'Call aaaWFBuildCatFN 0'|Out-Null;Start-Sleep -Seconds 1
Send-XR @('hand l to grip -.22 .96 -.38 -8 45 -8 500','hand r to grip .28 .82 -.3 0 20 0 500','grip r 1');Start-Sleep -Seconds 1
function Field {Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json}
$before=Field
Send-XR @('hand r to grip .28 1.15 -.3 0 -15 0 700');Start-Sleep -Seconds 1
$after=Field
Assert-Equal ([Math]::Abs($after.point[2]-$before.point[2]) -gt 10) $true 'Held pointer moves preview vertically in free space'
Send-XR @('grip r 0');Start-Sleep -Milliseconds 300
$frozen=Field
Send-XR @('hand r to grip .35 .8 -.25 30 40 0 700');Start-Sleep -Seconds 1
$after=Field
Assert-Equal ([Math]::Abs($after.point[2]-$frozen.point[2]) -lt .1) $true 'Release freezes preview for inspection'
Save-Eyes 'headset-controls-field-device'|Out-Host
Write-Output 'PASS: device free-space movement and release freeze'
