. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 0 0','btn a press 180')
Send-Game 'load SC_QA_fixture' | Out-Null
Start-Sleep -Seconds 5
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game 'sc_features'|Out-Null;Start-Sleep -Milliseconds 450
if(((Get-Addon).featureMask -band (1 -shl 22)) -eq 0){Send-Game 'sc_feature_event 22'|Out-Null;Start-Sleep -Milliseconds 250}
Send-Game 'sc_feature_event 24'|Out-Null;Start-Sleep -Milliseconds 400
Send-Game @('player.SetAV Health 10000','player.SetRestrained 0','set timescale to 0') | Out-Null
$a=Get-Addon
Assert-Equal ($a.book.form -gt 0) $true 'Book is a loaded weapon inventory record'
$form='{0:X8}' -f [uint32]$a.book.form
Assert-Equal (Get-Native "player.GetItemCount $form") 1 'One book added to inventory'
Send-XR @('hand l grip pose -0.13 0.81 -0.39 78.74 13.11 -130.72','hand r grip pose 0.24 0.82 -0.38 0 35 0','head to 0 1.1 0 0 -20 0 900')
Send-Game @("player.EquipItem $form",'player.SetWeaponOut 1')|Out-Null
Start-Sleep -Seconds 3
$a=Get-Addon
Assert-Equal $a.book.active $true 'Equipping opens reader'
Assert-Equal $a.weaponHand 0 'Book draws into left hand'
Save-Eyes 'controls-book-current'|Out-Null
Send-Game 'sc_rig_snapshot'|Out-Null
Assert-Equal $a.book.visible $true 'Book model found in native weapon scene'
Send-XR @('trigger r 0','trigger l 0');Start-Sleep -Milliseconds 100
Send-XR 'trigger r 1';Start-Sleep -Milliseconds 650
Assert-Equal (Get-Addon).book.page 1 'Right index trigger advances'
Start-Sleep -Milliseconds 600
Assert-Equal (Get-Addon).book.page 1 'Holding trigger does not repeat'
Send-XR @('trigger r 0','trigger l 1');Start-Sleep -Milliseconds 650
Assert-Equal (Get-Addon).book.page 0 'Left index trigger returns'
Send-XR 'trigger l 0'
Save-Eyes 'controls-book-return'|Out-Null
for($page=1;$page -le 5;$page++){
 Send-XR 'trigger r 1';Start-Sleep -Milliseconds 550;Send-XR 'trigger r 0';Start-Sleep -Milliseconds 120
 Assert-Equal (Get-Addon).book.page $page "Spread $page opens"
 Save-Eyes "controls-book-spread-$page"|Out-Null
}
for($page=4;$page -ge 0;$page--){
 Send-XR 'trigger l 1';Start-Sleep -Milliseconds 550;Send-XR 'trigger l 0';Start-Sleep -Milliseconds 120
 Assert-Equal (Get-Addon).book.page $page "Spread $page returns"
}
Send-XR 'video on'
$pidGame=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$record=Start-Process -FilePath 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @("`"$PSScriptRoot\record-eyes.py`"",'--pid',$pidGame,'--out',"`"$script:Repo\outputs\controls-book-stereo.mp4`"",'--seconds',22,'--fps',30) -WindowStyle Hidden -PassThru
try {
 Start-Sleep -Seconds 2
 Send-XR @('hand l to grip -0.11 0.86 -0.43 80 12 -129 1600','hand r to grip 0.22 0.85 -0.40 -8 35 -5 1500')
 Start-Sleep -Seconds 3
 Send-XR 'trigger r 1';Start-Sleep -Milliseconds 500;Send-XR 'trigger r 0'
 Start-Sleep -Seconds 4
 Send-XR @('hand l to grip -0.13 0.85 -0.40 76 15 -132 1700','head to 0.025 1.1 0 1 -21 0 1700')
 Start-Sleep -Seconds 2
 Send-XR 'trigger l 1';Start-Sleep -Milliseconds 500;Send-XR 'trigger l 0'
 Start-Sleep -Seconds 4
 if(!$record.WaitForExit(12000)){throw 'Book recording exceeded its bound'}
 Assert-Equal $record.ExitCode 0 'Book video encoded'
}finally{Send-XR 'video off';if(!$record.HasExited){Stop-Process -Id $record.Id -Force}}
Send-XR 'btn b press 150';Start-Sleep -Milliseconds 1200
Assert-Equal (Get-Addon).book.active $false 'B puts book away'
Assert-Equal (Get-Native "player.GetItemCount $form") 1 'Reading does not consume book'
Send-Game 'player.SetWeaponOut 1'|Out-Null;Start-Sleep -Seconds 2
Assert-Equal (Get-Addon).book.active $true 'Book can be drawn again'
Send-XR 'grip l 1';Start-Sleep -Milliseconds 250;Send-XR 'btn x press 150';Start-Sleep -Seconds 2
$a=Get-Addon;$world=[uint32]$a.book.worldRef
Assert-Equal ($world -gt 0) $true 'Squeeze transfers one inventory book to world'
Assert-Equal $a.nativeGrabRef $world 'Native grab owns physical book'
Assert-Equal (Get-Native "player.GetItemCount $form") 0 'Physical book is removed once from inventory'
Save-Eyes 'controls-book-physical-held'|Out-Null
Send-XR 'grip l 0';Start-Sleep -Seconds 3
Assert-Equal ((Get-Addon).nativeGrabRef -eq $world) $false 'Release hands book to native physics'
$id='{0:X8}' -f $world
Send-Game "sc_target $id"|Out-Null
Get-Content "$script:Session\target-probe.json"|Set-Content "$script:Repo\evidence\book-rest-target.json"
Save-Eyes 'controls-book-set-down'|Out-Null
Write-Output 'PASS native inventory and two-trigger book controls'
