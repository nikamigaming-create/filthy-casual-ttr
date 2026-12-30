. "$PSScriptRoot\settlement-builder.ps1"
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 2 'Native building mode opens from VR menu'
Send-Game @('player.AddItem TMMiscWood 1000','player.AddItem aaaWFStone 1000','player.AddItem TMMiscCloth 1000','player.AddItem TMMiscGlass 1000','player.AddItem ScrapElectronics 1000')|Out-Null
$before=Get-Native 'aaaObjectPlaceingQuest.FormListIndex'
Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 180

Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 650
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') ($before+1) 'Right VR stick selects the next build object'
$category=Get-Native 'aaaWFBuildCat'
Send-XR @('grip r 1');Start-Sleep -Milliseconds 200
Send-XR @('grip r 0');Start-Sleep -Milliseconds 500
Assert-Equal (Get-Native 'aaaWFBuildCat') ($category+1) 'Right grip changes building category'
Send-XR @('grip l 1');Start-Sleep -Milliseconds 200
Send-XR @('grip l 0');Start-Sleep -Milliseconds 500
Assert-Equal (Get-Native 'aaaWFBuildCat') $category 'Left grip restores previous category'
$angle=Get-Native 'aaaObjectPlaceingQuest.activemarkerZAPFaceing'
Send-XR @('trigger r 0.8');Start-Sleep -Milliseconds 400
Send-XR @('trigger r 0');Start-Sleep -Milliseconds 300
Assert-Equal ((Get-Native 'aaaObjectPlaceingQuest.activemarkerZAPFaceing') -ne $angle) $true 'VR trigger rotates native preview'
$wood=Get-Native 'player.GetItemCount TMMiscWood'
Send-XR @('btn a press 180');Start-Sleep -Milliseconds 1300
Send-XR @('btn a press 180');Start-Sleep -Milliseconds 1800
Assert-Equal (Get-Native 'player.GetItemCount TMMiscWood') ($wood-4) 'Native campfire placement charges materials once'
Save-Eyes 'settlement-first-built'
Send-XR @('btn b press 1400');Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 0 'VR B exits building cleanly'
Assert-Equal (Get-Native 'MenuMode') 0 'Builder cancel does not leak into a native menu'
Send-Game @('save FC_Settlement_Draft')|Out-Null
Start-Sleep -Seconds 2
