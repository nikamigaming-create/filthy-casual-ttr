. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -15 0','btn a press 180')
Send-Game @('load FC_RobCo_Fort_Showcase')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 120');Start-Sleep -Milliseconds 400}
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','ResetQuest J3XRadioMenu','StartQuest J3XRadioMenu')|Out-Null;Start-Sleep -Seconds 2
Send-XR @('btn b press 120');Start-Sleep -Milliseconds 500
Send-Game @('player.AddItem aaaSettlementGuardTowerING 1','player.AddItem SpareParts 1000','player.AddItem TMMiscWood 1000','player.AddItem aaaWFStone 1000','set aaaWFBuildGround to 0','set aaaWFBuildCat to 6')|Out-Null
Get-Native 'Call aaaWFBuildCatFN 0'|Out-Null;Start-Sleep -Seconds 1
Send-XR @('hand l to grip -.22 .96 -.38 -8 45 -8 500','hand r to grip .28 .82 -.3 0 20 0 500','grip r 1');Start-Sleep -Seconds 1
function Field {Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json}

Send-XR @('grip r 0');Start-Sleep -Milliseconds 250
$plan=Get-Native 'ListGetFormIndex aaaWFFortPlanItems aaaSettlementGuardTowerING'
for($i=0;$i -lt 35;$i++){
 if((Get-Native 'aaaObjectPlaceingQuest.FormListIndex') -eq $plan){break}
 Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 110;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 550
}
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $plan 'Selected actual Guard Tower blueprint'
Send-XR @('grip r 1');Start-Sleep -Milliseconds 250
$before=Field
Send-XR @('hand r to grip .28 1.15 -.3 0 -15 0 700');Start-Sleep -Seconds 1
$after=Field
Assert-Equal ([Math]::Abs($after.point[2]-$before.point[2]) -gt 10) $true 'Held pointer moves preview vertically in free space'
Send-XR @('grip r 0');Start-Sleep -Milliseconds 300
$frozen=Field
Send-XR @('hand r to grip .35 .8 -.25 30 40 0 700');Start-Sleep -Seconds 1
$after=Field
Assert-Equal ([Math]::Abs($after.point[2]-$frozen.point[2]) -lt .1) $true 'Release freezes preview for inspection'

# Native debounces may ignore the second fast click: the bridge must queue it.
Send-XR @('btn a press 100');Start-Sleep -Milliseconds 300
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 5 'First physical click enters native review'
Send-XR @('btn a press 100');Start-Sleep -Milliseconds 1600
Assert-Equal ((Get-Native 'aaaObjectPlaceingQuest.Stage') -ne 5) $true 'Second rapid click commits after native cooldown'
Start-Sleep -Seconds 2
if((Field).deviceMenu){Send-XR @('btn a press 120');Start-Sleep -Seconds 2}
Save-Eyes 'feedback-build-commit'|Out-Host
$built=Get-Native 'Call (CompileScript "FCSettlementFind.txt") aaaSettlementGuardTower'
Assert-Equal ($built -ne 0) $true 'An actual constructed tower exists'
$builtHex=('{0:X8}' -f ([long]$built -band 4294967295))
$placed=@()
for($axis=0;$axis -lt 3;$axis++){$placed+=Get-Native ('Call (CompileScript "FCSettlementValue.txt") (StringToRef "'+$builtHex+'") '+$axis)}
$placementError=[Math]::Sqrt([Math]::Pow($placed[0]-$frozen.point[0],2)+[Math]::Pow($placed[1]-$frozen.point[1],2)+[Math]::Pow($placed[2]-$frozen.point[2],2))
Assert-Equal ($placementError -lt 5) $true 'Actual tower committed at the selected preview position'
Send-XR @('btn b press 1800');Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 0 'Build mode closes cleanly'
Send-Game @('ResetQuest J3XRadioMenu','StartQuest J3XRadioMenu')|Out-Null;Start-Sleep -Seconds 1
Send-XR @('hand l to grip -.12 1.0 -.4 -8 50 -8 700','hand r to grip .22 .85 -.35 5 55 5 700','head to 0 1.1 0 0 -20 0 700');Start-Sleep -Seconds 1
Save-Eyes 'feedback-device-readability'|Out-Host
Assert-Equal (Field).deviceMenu 1 'Native orders on device'
Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 100;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 150
Send-XR @('btn a press 120');Start-Sleep -Seconds 1
Assert-Equal (Field).deviceMenu 1 'Squad submenu on device'
Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 100;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 350
Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 100;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 150
Send-XR @('btn a press 120');Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'J3XAlphaSquadGlobalCommand') 1 'Guard order submitted through controller'
Send-XR @('btn b press 120');Start-Sleep -Seconds 1
Send-Game @('save FC_Feedback_Persistence_QA')|Out-Null;Start-Sleep -Seconds 2
Send-Game @('load FC_Feedback_Persistence_QA')|Out-Null;Start-Sleep -Seconds 7
Assert-Equal (Get-Native 'J3XAlphaSquadGlobalCommand') 1 'Guard order survives save/load'
Assert-Equal (Get-Native ('IsFormValid (StringToRef "'+$builtHex+'")')) 1 'Constructed tower survives save/load' 
for($axis=0;$axis -lt 3;$axis++){
 $actual=Get-Native ('Call (CompileScript "FCSettlementValue.txt") (StringToRef "'+$builtHex+'") '+$axis)
 Assert-Equal ([Math]::Abs($actual-$placed[$axis]) -lt .1) $true ("Built tower axis "+$axis+" survives reload unchanged")
}
Assert-Equal (Get-Native ('Call (CompileScript "FCSettlementValue.txt") (StringToRef "'+$builtHex+'") 3')) 0 'Built tower remains enabled after reload'
Write-Output 'PASS: native preview, actual placement, rapid confirmation, guard and reload' 

