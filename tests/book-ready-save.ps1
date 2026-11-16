. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 0 0','btn a press 180')
Send-Game 'load FC_Vehicles_Stocked'|Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
$a=Get-Addon
Assert-Equal (Get-Native 'player.GetDead') 0 'Stocked test character is alive'
Assert-Equal ($a.book.form -gt 0) $true 'Book form available in stocked test save'
$form='{0:X8}' -f [uint32]$a.book.form
Assert-Equal (Get-Native "player.GetItemCount $form") 1 'Exactly one book is present'
Send-Game @("player.EquipItem $form",'player.SetWeaponOut 1')|Out-Null
Start-Sleep -Seconds 6
$a=Get-Addon
Assert-Equal $a.book.active $true 'Book opens before saving'
Assert-Equal $a.weaponHand 0 'Book is in the left hand'
Send-Game 'save FC_Book_Ready'|Out-Null
Start-Sleep -Seconds 2
Send-Game 'load FC_Book_Ready'|Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Start-Sleep -Seconds 2
$a=Get-Addon
Assert-Equal (Get-Native "player.GetItemCount $form") 1 'Reload preserves exactly one book'
Assert-Equal $a.book.active $true 'Saved book is ready to read after reload'
Assert-Equal $a.weaponHand 0 'Reloaded book remains left-handed'
Write-Output 'PASS FC_Book_Ready native save/load'
