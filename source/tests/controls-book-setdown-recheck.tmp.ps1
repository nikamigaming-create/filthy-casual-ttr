. "$PSScriptRoot\runtime-helpers.ps1"
function Target([string]$Ref){Send-Game "sc_target $Ref"|Out-Null;Get-Content "$script:Session\target-probe.json" -Raw|ConvertFrom-Json}
function MoveBook([string]$Ref,[double[]]$P){
 $t=Target $Ref;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $q=@();for($j=0;$j -lt 3;$j++){$q+=($s.handL.pos[$j]+$P[$j]-$t.tracking[$j])}
 Send-XR ('hand l to grip {0:F5} {1:F5} {2:F5} 78.74 13.11 -130.72 1600' -f $q[0],$q[1],$q[2]);Start-Sleep -Milliseconds 1850
}
function PickupBook([string]$Ref){
 Send-XR 'grip l 0';Start-Sleep -Milliseconds 150
 for($i=0;$i -lt 4;$i++){
  $a=Get-Addon;$t=Target $Ref;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
  $q=@();for($j=0;$j -lt 3;$j++){$q+=($s.handL.pos[$j]+$t.tracking[$j]-$a.nativeGripTracking[0][$j])};$q[1]+=.015
  Send-XR ('hand l to grip {0:F5} {1:F5} {2:F5} 78.74 13.11 -130.72 1200' -f $q[0],$q[1],$q[2]);Start-Sleep -Milliseconds 1400
  Send-XR 'grip l 1';Start-Sleep -Milliseconds 400
  if((Get-Addon).nativeGrabRef -eq [Convert]::ToUInt32($Ref,16)){return}
  Send-XR 'grip l 0'
 }
 throw 'Book could not be picked up with native left grip'
}
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -25 0','btn a press 180')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 5
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetAV Health 10000','set timescale to 0','player.MoveTo 0010A47F 0 -45 0','player.SetAngle Z 0')|Out-Null
Start-Sleep -Seconds 2
. "$PSScriptRoot/filthy-feature-ui-helpers.ps1"
$originalBook=[bool]((Get-Addon).featureMask -band (1 -shl 22))
try {
 if(!$originalBook){Set-BookGate $true}
$a=Get-Addon;$form='{0:X8}' -f [uint32]$a.book.form
Assert-Equal (($a.featureMask -band (1 -shl 22)) -ne 0) $true 'Book feature enabled in pickup check'
Assert-Equal (Get-Native "player.GetItemCount $form") 1 'Book grant follows loaded save, not previous session marker'
Send-XR @('hand l grip pose -0.13 0.81 -0.39 78.74 13.11 -130.72','hand r grip pose .3 .6 -.1 0 0 0')
Send-Game @("player.EquipItem $form",'player.SetWeaponOut 1')|Out-Null;Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).book.active $true 'Reader opens at table'
if($script:BookFilm){
 Send-XR 'video on'
 $stop="$script:Repo\outputs\controls-book-film.stop";if(Test-Path $stop){Remove-Item -LiteralPath $stop}
 $pidGame=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
 $script:BookRecorder=Start-Process -FilePath 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @("`"$PSScriptRoot\record-eyes.py`"",'--pid',$pidGame,'--out',"`"$script:Repo\outputs\controls-book-stereo.mp4`"",'--seconds',120,'--fps',30,'--stop-file',"`"$stop`"") -WindowStyle Hidden -PassThru
 Start-Sleep -Seconds 3
 for($page=1;$page -le 5;$page++){
  Send-XR 'trigger r 1';Start-Sleep -Milliseconds 650;Send-XR 'trigger r 0'
  Assert-Equal (Get-Addon).book.page $page "Final illustrated spread $page opens"
  Save-Eyes "book-final-spread-$page"|Out-Null
  Send-XR ('hand l to grip {0} .82 -.42 79 12 -130 1800' -f (-.13+.008*($page%2)))
  Start-Sleep -Milliseconds 2500
 }
}
if(!$script:BookFilm){
 for($page=1;$page -le 5;$page++){
  Send-XR 'trigger r 1';Start-Sleep -Milliseconds 550;Send-XR 'trigger r 0';Start-Sleep -Milliseconds 120
  Assert-Equal (Get-Addon).book.page $page "Book spread $page opens"
 }
}
Send-XR 'trigger l 1';Start-Sleep -Milliseconds 550;Send-XR 'trigger l 0'
Assert-Equal (Get-Addon).book.page 4 'Previous page responds'
Save-Eyes 'book-table-reading'|Out-Null
$table=Target '0010A47F';Assert-Equal $table.ok $true 'Existing game table located'
Send-XR 'grip l 1';Start-Sleep -Milliseconds 250;Send-XR 'btn x press 150';Start-Sleep -Seconds 2
$a=Get-Addon;$world=[uint32]$a.book.worldRef;$id='{0:X8}' -f $world
Assert-Equal ($world -gt 0) $true 'One physical book created from inventory'
Assert-Equal $a.nativeGrabRef $world 'Native left grab owns closed book'
Save-Eyes 'book-table-physical-grip'|Out-Null
# Approach over the free side of the table, then lower the book before letting go.
MoveBook $id @(($table.tracking[0]+.14),($table.tracking[1]+.55),($table.tracking[2]+.07))
MoveBook $id @(($table.tracking[0]+.14),($table.tracking[1]+.37),($table.tracking[2]+.07))
Start-Sleep -Milliseconds 550
$beforeRelease=Target $id
Save-Eyes 'book-table-before-release'|Out-Null
Send-XR 'grip l 0';Start-Sleep -Seconds 3
Send-XR @('hand l to grip -.35 .6 -.1 0 0 0 1000','head to 0 1.1 0 0 -35 0 1000');Start-Sleep -Milliseconds 1200
$rest=Target $id;Start-Sleep -Milliseconds 800;$rest2=Target $id
@{table=$table;held=$beforeRelease;rest=$rest;rest2=$rest2}|ConvertTo-Json -Depth 5|Set-Content "$script:Repo\evidence\book-table-contact.json"
Save-Eyes 'book-table-set-down'|Out-Null
$drift=0;for($i=0;$i -lt 3;$i++){$drift+=[Math]::Pow(($rest.tracking[$i]-$rest2.tracking[$i]),2)}
Assert-Equal ($drift -lt .0001) $true 'Book settles without floating or jitter'
Assert-Equal ($rest2.tracking[1] -gt $table.tracking[1]+.10) $true 'Book rests on the tabletop above its centre'
Save-Eyes 'book-table-set-down'|Out-Null
Send-Game 'save FC_QA_BookPlaced'|Out-Null;Start-Sleep -Seconds 1
Send-Game 'load FC_QA_BookPlaced'|Out-Null;Start-Sleep -Seconds 5
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Assert-Equal (Get-Native "player.GetItemCount $form") 0 'Loading placed book does not duplicate inventory copy'
Assert-Equal (Target $id).ok $true 'Placed book survives native save and load'
PickupBook $id
Assert-Equal (Get-Addon).nativeGrabRef $world 'Native grip picks up the same world reference'
MoveBook $id @(-.12,.85,-.4)
Save-Eyes 'book-table-picked-up'|Out-Null
Send-XR 'btn x press 180';Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native "player.GetItemCount $form") 1 'Native X take returns book to inventory once'
Send-XR 'grip l 0';Start-Sleep -Milliseconds 200
Send-Game @("player.EquipItem $form",'player.SetWeaponOut 1')|Out-Null;Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).book.active $true 'Recovered book opens normally'
if($script:BookFilm){
 Start-Sleep -Seconds 3;Set-Content -LiteralPath $stop -Value stop
 if(!$script:BookRecorder.WaitForExit(12000)){throw 'Book recording exceeded its bound'}
 Assert-Equal $script:BookRecorder.ExitCode 0 'Final book pickup recording encoded'
 Send-XR 'video off'
}
Set-BookGate $false
Assert-Equal (Get-Addon).book.active $false 'Opting out closes reader'
Assert-Equal (Get-Native "player.GetItemCount $form") 1 'Opting out preserves owned inventory item'
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 5
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 300}
Assert-Equal (Get-Native "player.GetItemCount $form") 0 'Disabled book does not grant an inventory item'
Write-Output 'PASS book table set-down, native pickup, inventory recovery and opt-out'

} finally {
 if([bool]((Get-Addon).featureMask -band (1 -shl 22)) -ne $originalBook){Set-BookGate $originalBook}
}
