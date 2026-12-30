. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -25 0','btn a press 180')
Send-Game 'load FC_Book_Ready'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Send-Game 'tcai'|Out-Null
Park-Hands
Send-XR @('hand l grip pose -.13 .81 -.39 78.74 13.11 -130.72','hand r grip pose .3 .65 -.15 0 35 0')
Start-Sleep -Seconds 1
$a=Get-Addon;$form='{0:X8}' -f [uint32]$a.book.form
Assert-Equal $a.book.active $true 'Book reader active'
Assert-Equal $a.bookHoldingHand 0 'Initial reader follows native left hand'
$count=Get-Native "player.GetItemCount $form"
Send-XR 'grip l 1';Start-Sleep -Milliseconds 600
Assert-Equal (Get-Addon).weaponHand -1 'Squeeze returns book to native weapon control'
Assert-Equal (Get-Native "player.GetItemCount $form") $count 'Normal squeeze does not drop the inventory book'
Assert-Equal (Get-Addon).book.dropPending $false 'Normal squeeze does not create a loose book'
Send-XR 'grip l 0';Start-Sleep -Seconds 3
Assert-Equal (Get-Native 'player.IsWeaponOut') 0 'Native grip release holsters the book'
Assert-Equal (Get-Addon).book.active $false 'Reader stays closed after native holster'
foreach($height in @(.95,1.10,1.25,1.45)){
 Send-XR @('grip r 0',("hand r grip pose .20 {0:F2} .15 0 0 0" -f $height));Start-Sleep -Milliseconds 250
 Send-XR 'grip r 1';Start-Sleep -Milliseconds 650
 if((Get-Native 'player.IsWeaponOut') -ne 0){break}
}
Send-XR @('hand r grip pose .13 .81 -.39 -78.74 13.11 130.72','hand l grip pose -.3 .65 -.15 0 35 0')
Start-Sleep -Milliseconds 800
$a=Get-Addon
Assert-Equal $a.nativeWeaponHand 1 'Native shoulder grip draws into right hand'
Assert-Equal $a.bookHoldingHand 1 'Reader follows native right hand without forcing left'
Assert-Equal $a.book.visible $true 'Right-hand reader remains visible'
Save-Eyes 'book-native-right-hand'|Out-Null
Send-XR 'hand r to grip .13 .81 -.39 -78.74 13.11 100.72 500';Start-Sleep -Milliseconds 650
Save-Eyes 'book-native-right-edge'|Out-Null
Send-XR 'hand r to grip .13 .81 -.39 -78.74 13.11 -49.28 600';Start-Sleep -Milliseconds 750
Save-Eyes 'book-native-right-back'|Out-Null
Send-XR 'hand r to grip .13 .81 -.39 -78.74 13.11 130.72 500';Start-Sleep -Milliseconds 650
Send-XR @('trigger r 0','trigger l 0');Start-Sleep -Milliseconds 200
$page=$a.book.page
Send-XR 'trigger r 1';Start-Sleep -Milliseconds 700
Assert-Equal (Get-Addon).book.page ($page+1) 'Paging works in the right hand'
Send-XR 'trigger r 0'
Send-XR 'grip r 1';Start-Sleep -Milliseconds 400
Send-XR @('hand l to grip .02 .81 -.39 0 35 0 600','grip l 1');Start-Sleep -Milliseconds 900
Save-Eyes 'book-native-two-grips'|Out-Null
Assert-Equal (Get-Native "player.GetItemCount $form") $count 'Two grips preserve inventory ownership'
Send-XR 'btn b press 160';Start-Sleep -Milliseconds 1200
Assert-Equal (Get-Native 'player.IsWeaponOut') 0 'B holsters with both grips held'
Assert-Equal (Get-Addon).book.active $false 'Book does not force itself back into a hand'
Send-XR @('grip l 0','grip r 0')
Send-XR ("hand r grip pose .20 {0:F2} .15 0 0 0" -f $height);Start-Sleep -Milliseconds 250
Send-XR 'grip r 1';Start-Sleep -Milliseconds 650
Send-XR 'hand r to grip .13 .81 -.39 -78.74 13.11 130.72 500';Start-Sleep -Milliseconds 700
Send-XR 'btn a press 150';Start-Sleep -Seconds 2
$a=Get-Addon
Assert-Equal ($a.book.worldRef -gt 0) $true 'Grip plus A intentionally transfers right-hand book to world'
Assert-Equal $a.nativeGrabRef $a.book.worldRef 'Native grab owns physical book'
Assert-Equal $a.nativeGrabHand 1 'Physical book stays in requested right hand'
Assert-Equal (Get-Native "player.GetItemCount $form") ($count-1) 'Only intentional drop removes inventory copy'
Send-XR 'grip r 0';Start-Sleep -Seconds 1
Send-Game 'tcai'|Out-Null
Write-Output 'PASS book weapon handling and deliberate physical transfer; inspect two-hand visuals separately'
