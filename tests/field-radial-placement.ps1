. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_Settlement_Ready')|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 12;$i++){if((Get-Addon).menu){Send-XR @('btn a press 140')};Start-Sleep -Milliseconds 500}
Park-Hands
Send-XR @('hand l grip pose -.25 .8 -.32 -8 50 -8','hand r grip pose .2 .85 -.35 5 55 5')
Start-Sleep -Milliseconds 600
Save-Eyes 'field-stock-before-kit'|Out-Host
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 14','player.SetPos X -54000','player.SetPos Y -78900','player.SetAngle Z 0','player.AddItem aaaWFPlanJunkWall1 1','player.AddItem SpareParts 500','player.AddItem TMMiscWood 500','player.AddItem ScrapMetal 500','set aaaWFBuildGround to 1','set aaaWFBuildCat to 6')|Out-Null
Assert-Equal (Get-Native 'Call aaaWFBuildCatFN 0') 1 'Native construction catalog opened'
Start-Sleep -Seconds 1
$target=Get-Native 'ListGetFormIndex aaaWFFortPlanItems aaaWFPlanJunkWall1'
for($i=0;$i -lt 25;$i++){
 if((Get-Native 'aaaObjectPlaceingQuest.FormListIndex') -eq $target){break}
 Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 130;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 330
}
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $target 'Junk wall selected using VR navigation'

Send-XR @('hand l to grip -.25 .80 -.32 -8 50 -8 1000','hand r to grip .20 .85 -.35 5 55 5 1000','hand r grip pose .20 .85 -.35 0 55 5','touch l index on','touch r index on')
Start-Sleep -Seconds 2
function Snapshot {Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json}
Write-Output (Snapshot|ConvertTo-Json -Compress)
Send-XR @('grip r 1');Start-Sleep -Milliseconds 500
$before=Get-Native 'Call (CompileScript "FCSettlementValue.txt") (GetRefVariable "Activemarker" aaaObjectPlaceingQuest) 0'
Send-XR @('hand r grip pose .20 .85 -.35 25 55 5');Start-Sleep -Seconds 1
$after=Get-Native 'Call (CompileScript "FCSettlementValue.txt") (GetRefVariable "Activemarker" aaaObjectPlaceingQuest) 0'
Write-Output (Snapshot|ConvertTo-Json -Compress)
Write-Output "Native preview X: $before -> $after"
Save-Eyes 'radial-builder-first'|Out-Host
Assert-Equal ([Math]::Abs($after-$before) -gt 10) $true 'Native construction preview pivots with held probe'
$range=(Snapshot).distance
Send-XR @('stick r 0 .8');Start-Sleep -Milliseconds 700;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 200
Assert-Equal ((Snapshot).distance -gt $range+100) $true 'Held stick extends preview radius'
Send-XR @('grip r 0');Start-Sleep -Milliseconds 350
$frozen=(Snapshot).point
Send-XR @('hand r grip pose .20 .85 -.35 -25 55 5');Start-Sleep -Milliseconds 650
Assert-Equal ((Snapshot).point[0]) $frozen[0] 'Release holds world placement while hand moves'
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 2 'Release does not spend materials or place'
Send-XR @('btn a press 180');Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 5 'A opens original construction confirmation'
Save-Eyes 'radial-builder-confirm'|Out-Host
Send-XR @('btn a press 180');Start-Sleep -Seconds 2
Write-Output ('After commit stage='+(Get-Native 'aaaObjectPlaceingQuest.Stage'))
Send-XR @('btn b press 1700');Start-Sleep -Seconds 2
# Same movement, lock and explicit confirmation on an original commander flag.
Send-Game @('J3XVertibirdMarkerRed.MoveTo player','J3XVertibirdMarkerRed.Enable','set J3XVertibirdMarkerQuest.activemarker to J3XVertibirdMarkerRed','set J3XVertibirdMarkerQuest.setup to 0')|Out-Null
Send-XR @('hand r grip pose .20 .85 -.35 -12 55 5');Start-Sleep -Seconds 1
Send-XR @('grip r 1');Start-Sleep -Milliseconds 400
$before=Get-Native 'J3XVertibirdMarkerRed.GetPos X'
Send-XR @('hand r grip pose .20 .85 -.35 18 55 5','stick r 0 .6');Start-Sleep -Milliseconds 650;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 200
$after=Get-Native 'J3XVertibirdMarkerRed.GetPos X'
Assert-Equal ([Math]::Abs($after-$before) -gt 10) $true 'Original command marker uses same radial hold and sweep'
Send-XR @('grip r 0');Start-Sleep -Milliseconds 300
$frozen=Get-Native 'J3XVertibirdMarkerRed.GetPos X'
Send-XR @('hand r grip pose .20 .85 -.35 -30 55 5');Start-Sleep -Milliseconds 500
Assert-Equal ([Math]::Abs((Get-Native 'J3XVertibirdMarkerRed.GetPos X')-$frozen) -lt 1) $true 'Released command flag remains fixed'
Assert-Equal ((Get-Native 'J3XVertibirdMarkerQuest.activemarker') -ne 0) $true 'Release does not confirm command marker'
Save-Eyes 'radial-enclave-inspect'|Out-Host
Send-XR @('btn a press 180');Start-Sleep -Milliseconds 600
Assert-Equal (Get-Native 'J3XVertibirdMarkerQuest.activemarker') 0 'A confirms original command marker'

Assert-Equal (Snapshot).screen 1 'Live native texture is visible on the physical device'
Send-XR @('hand l to grip -.12 1.0 -.40 -8 50 -8 900','grip l 1','hand r to grip .22 .85 -.35 5 55 5 900','head to 0 1.1 0 0 -20 0 900')
Start-Sleep -Seconds 1
Send-XR @('btn x press 180');Start-Sleep -Seconds 2
Assert-Equal (Snapshot).deviceMenu 1 'Original Enclave radio menu redirected to physical screen'
Assert-Equal (Get-Native 'MenuMode') 0 'Command choices never open the native pop-up overlay'
Save-Eyes 'field-command-live-screen'|Out-Host
Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 100;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 300
Send-XR @('btn a press 180');Start-Sleep -Seconds 2
Save-Eyes 'field-command-squad-orders'|Out-Host
Assert-Equal (Snapshot).deviceMenu 1 'Squad-order choices stay on the same device'
Assert-Equal (Get-Native 'MenuMode') 0 'Nested command menu also avoids overlay'
Send-XR @('btn b press 180');Start-Sleep -Seconds 1
Write-Output 'PASS: shared placement, real device screen, original nested command menus'

