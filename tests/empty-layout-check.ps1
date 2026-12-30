# The Forts quest can reissue its own aid item. Exercise an empty saved
# wheel without deleting that item or changing the player's default profile.
$forms=@('00015163','00050F8F','00015165','00015166','00015168','00015169')
foreach($base in $forms){
 $count=[int](Get-Native "player.GetItemCount $base")
 if($count -gt 0){Send-Game "player.RemoveItem $base $count 1"|Out-Null}
 Assert-Equal (Get-Native "player.GetItemCount $base") 0 "Fixture has no $base"
}
$save='Call (CompileScript "FilthyCasual/Player/WheelProfileSave.txt") 3 '+($forms -join ' ')
Assert-Equal (Get-Native $save) 6 'Six empty slots saved'
Send-Game 'player.AuxVarSetFlt "_FC.AidWheel.Active" 3'|Out-Null
Park-Hands
Open-CapWheel l
Start-Sleep -Milliseconds 350
Assert-Equal (Get-Addon).openHand 0 'Empty aid layout opens'
Assert-Equal (Get-Addon).previews.Count 1 'Empty layout still has center cap'
Assert-Equal (Get-Addon).previews[0].slot 6 'Only the cap remains'
Send-XR 'btn a press 180'
Start-Sleep -Milliseconds 250
Assert-Equal (Get-Addon).previews.Count 1 'Paging an empty selector is safe'
Touch-Slot 6 1 $right | Out-Null
Assert-Equal (Get-Addon).openHand -1 'Empty selector cap closes cleanly'
