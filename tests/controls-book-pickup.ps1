param([switch]$Showcase)
. "$PSScriptRoot\runtime-helpers.ps1"
function Review-Table([int]$step){
 if(!$privateQA){return}
 $pair=& "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Out "$script:Session/inspect" -Quiet
 Add-Type -AssemblyName System.Drawing
 $pic=[Drawing.Image]::FromFile($pair.Sbs)
 try{$pic.Save("$script:Session/book-$step.jpg",[Drawing.Imaging.ImageFormat]::Jpeg)}
 finally{$pic.Dispose()}
}
function Target([string]$Ref){Send-Game "sc_target $Ref"|Out-Null;Get-Content "$script:Session\target-probe.json" -Raw|ConvertFrom-Json}
$script:bookAngles='78.74 13.11 -130.72'
function Level-Book([string]$Ref,[string]$side){
 # Read the vertical component of the cover normal at three orientations.
 # XR uses pitch around X and roll around -Z, so these give y, -x and -z
 # of the cover normal in grip space. No movement commands go to the book.
 $best=[double]::MaxValue
 $probes=foreach($pose in '0 0','0 90','90 0'){
  Send-XR "hand $side to grip -.08 .83 -.44 0 $pose 480"
  Start-Sleep -Milliseconds 780
  $sample=Target $Ref
  if(!$sample.ok -or !$sample.height){throw 'Book missing during alignment'}
  [double]$sample.coverUp
 }
 $flat=[math]::Sqrt($probes[0]*$probes[0]+$probes[1]*$probes[1])
 $norm=[math]::Sqrt($flat*$flat+$probes[2]*$probes[2])
 if($norm -lt .5 -or $norm -gt 1.45){throw "Invalid cover normal samples $probes"}
 $roll=[math]::Round([math]::Atan2($probes[1],$probes[0])*180/[math]::PI)
 $pitch=[math]::Round([math]::Atan2($probes[2],$flat)*180/[math]::PI)
 Write-Output "Table=normal $probes pitch=$pitch roll=$roll"
 foreach($step in 25,12,6,3,1){
  foreach($axis in 0,1){
   $basePitch=$pitch
   $baseRoll=$roll
   foreach($offset in 0,(-$step),$step){
    $p=$basePitch
    $r=$baseRoll
    if($axis -eq 0){$p+=$offset}else{$r+=$offset}
    Send-XR "hand $side to grip -.08 .83 -.44 0 $p $r 240"
    Start-Sleep -Milliseconds 500
    $shape=Target $Ref
    if(!$shape.ok -or $shape.height -le 0){throw 'Lost the book mesh'}
    if($shape.height -lt $best){$pitch=$p;$roll=$r;$best=$shape.height}
    if($best -lt 3.0){break}
   }
   if($best -lt 3.0){break}
  }
  if($best -lt 3.0){break}
 }
 $script:bookAngles="0 $pitch $roll"
 Send-XR "hand $side to grip -.08 .83 -.44 $script:bookAngles 500"
 Start-Sleep -Milliseconds 800
 Write-Output "Table=level $script:bookAngles height=$best"
}
function MoveBook([string]$Ref,[double[]]$P,[string]$side="l"){
 $t=Target $Ref;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $pose=if($side -eq 'r'){$s.handR.pos}else{$s.handL.pos}
 $q=@();for($j=0;$j -lt 3;$j++){$q+=($pose[$j]+$P[$j]-$t.tracking[$j])}
 Send-XR ("hand $side to grip {0:F5} {1:F5} {2:F5} $script:bookAngles 1600" -f $q[0],$q[1],$q[2]);Start-Sleep -Milliseconds 1850
}
function PickupBook([string]$Ref){
 Send-XR 'grip l 0';Start-Sleep -Milliseconds 150
 if($privateQA){
  # Lean over the near edge. The book can slide to the far side of the
  # tray. A stationary seated left shoulder cannot reach across the table.
  $book=Target $Ref
  $leanX=[math]::Max(-.15,[math]::Min(.26,$book.tracking[0]-.09))
  $leanZ=[math]::Max(-.30,[math]::Min(0,$book.tracking[2]+.44))
  Send-XR ('head to {0:F4} .89 {1:F4} 0 -48 0 1000' -f $leanX,$leanZ)
  Start-Sleep -Milliseconds 1350
 }
 for($i=0;$i -lt 4;$i++){
  $a=Get-Addon;$t=Target $Ref;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
  if(!$t.ok){throw 'Placed book disappeared during pickup'}
  $q=@();for($j=0;$j -lt 3;$j++){$q+=($s.handL.pos[$j]+$t.tracking[$j]-$a.nativeGripTracking[0][$j])};$q[1]+=.015
  if($privateQA){
   if($i -eq 2){$q[0]-=.045}
   if($i -eq 3){$q[2]+=.05}
  }
  Send-XR ('hand l to grip {0:F5} {1:F5} {2:F5} 78.74 13.11 -130.72 1200' -f $q[0],$q[1],$q[2]);Start-Sleep -Milliseconds 1400
  if($privateQA){
   $touch=Get-Addon
   Write-Output "Pickup try=$i target=$($t.tracking) grip=$($touch.nativeGripTracking[0])"
  }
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
if($privateQA){
    $form='(GetFormFromMod "Filthy Casual Controls Book.esp" "800")'
    Assert-Equal (Get-Native $form) $a.book.form 'Book form matches the loaded plugin'
}
Assert-Equal (($a.featureMask -band (1 -shl 22)) -ne 0) $true 'Book feature enabled in pickup check'
Assert-Equal (Get-Native "player.GetItemCount $form") 1 'Book grant follows loaded save, not previous session marker'
# A 1.2 inventory draw can use either hand. Keep both at reading height
# and clear of native hip holsters while the selected hand is resolved.
Send-XR @('hand l grip pose -0.13 0.81 -0.39 78.74 13.11 -130.72','hand r grip pose .13 .81 -.39 -78.74 13.11 130.72')
if($privateQA -and $env:FC_QA_READER_GRIP -eq '1'){Send-XR 'grip r 1';Start-Sleep -Milliseconds 250}
Send-Game @("player.EquipItem $form",'player.SetWeaponOut 1')|Out-Null;Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).book.active $true 'Reader opens at table'
if($script:BookFilm){
 Send-XR 'video on'
 $stop="$script:Repo\outputs\controls-book-film.stop";if(Test-Path $stop){Remove-Item -LiteralPath $stop}
 $pidGame=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
 $script:BookRecorder=Start-Process -FilePath 'C:\Users\nbrys\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @("`"$PSScriptRoot\record-eyes.py`"",'--pid',$pidGame,'--out',"`"$script:Repo\outputs\controls-book-stereo.mp4`"",'--seconds',120,'--fps',30,'--stop-file',"`"$stop`"") -WindowStyle Hidden -PassThru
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
$side='l';$primary='x'
if($privateQA -and (Get-Addon).bookHoldingHand -eq 1){$side='r';$primary='a'}
Send-XR "grip $side 1";Start-Sleep -Milliseconds 350;Send-XR "btn $primary press 180";Start-Sleep -Seconds 2
$a=Get-Addon;$world=[uint32]$a.book.worldRef;$id='{0:X8}' -f $world
Assert-Equal ($world -gt 0) $true 'One physical book created from inventory'
if($privateQA){
 Write-Output ("Transfer side=$side native=$($a.nativeGrabHand) grab=$($a.nativeGrabRef) request=$($a.bookGrab) grip=$($a.nativeGripPoints[$a.bookGrab[0]]) palm=$($a.palms[$a.bookGrab[0]])")
}
Assert-Equal $a.nativeGrabRef $world 'Native grab owns closed book'
Save-Eyes 'book-table-physical-grip'|Out-Null
if($privateQA){
 # Move the actual held mesh above the clear side. A tilted cover needs
 # more clearance than a level one. Neither the controller origin nor a
 # single fixed offset guarantees that its lower edge clears the table.
 Level-Book $id $side
 $surface=$table.tracking[1]+$table.height/139.9825
  # Use the clear strip in front of the tray and discovery copy.
  $aimX=$table.tracking[0]-.043
  $aimZ=$table.tracking[2]+.175
 foreach($lift in .35,.24){
  MoveBook $id @($aimX,($surface+$lift),$aimZ) $side
 }
 for($step=0;$step -lt 10;$step++){
  $shape=Target $id
  if(!$shape.ok -or $shape.height -le 0 -or (Get-Addon).nativeGrabRef -ne $world){throw 'Lost held book above table'}
  $clearance=$shape.tracking[1]-$shape.height/139.9825-$surface
  $miss=[math]::Sqrt([math]::Pow($shape.tracking[0]-$aimX,2)+[math]::Pow($shape.tracking[2]-$aimZ,2))
  # The wooden tray rests about 5 cm above the table mesh. Leave room
  # for the cover and fingers before letting gravity take the closed book.
  if($clearance -ge .075 -and $clearance -le .118 -and $miss -lt .035){
   Start-Sleep -Milliseconds 480
   $next=Target $id
   $nextGap=$next.tracking[1]-$next.height/139.9825-$surface
   if($next.ok -and [Math]::Abs($clearance-$nextGap) -lt .012 -and $next.coverUp -gt .97){break}
   continue
  }
  $adjust=[math]::Max(-.065,[math]::Min(.08,(.096-$clearance)*.72))
  MoveBook $id @($aimX,($shape.tracking[1]+$adjust),$aimZ) $side
 }
}else{
 MoveBook $id @(($table.tracking[0]-.10),($table.tracking[1]+.65),($table.tracking[2]+.05)) $side
}
$beforeRelease=Target $id
if($privateQA){
 Write-Output "Table=$($table.tracking) held=$($beforeRelease.tracking) size=$($table.extent) height=$($table.height) bookHeight=$($beforeRelease.height)"
 $gap=$beforeRelease.tracking[1]-$beforeRelease.height/139.9825-$surface
 $radius=[math]::Sqrt([math]::Pow($beforeRelease.tracking[0]-$table.tracking[0],2)+[math]::Pow($beforeRelease.tracking[2]-$table.tracking[2],2))
 Write-Output "Table=clearance $gap radius=$radius"
 Assert-Equal ($gap -gt .015 -and $gap -lt .14 -and $radius -lt .21) $true 'Held book clears the tabletop before release'
}
Save-Eyes 'book-table-before-release'|Out-Null
Review-Table 0
Send-XR "grip $side 0"
if($privateQA){
 Start-Sleep -Milliseconds 190
 $fall=Target $id
 Write-Output "Table=release $($fall.tracking) owner=$((Get-Addon).nativeGrabHand)"
 Review-Table 1
}
Start-Sleep -Seconds 3
Send-XR @("hand $side to grip -.35 .6 -.1 0 0 0 1000",'head to 0 1.1 0 0 -35 0 1000');Start-Sleep -Milliseconds 1200
$rest=Target $id;Start-Sleep -Milliseconds 800;$rest2=Target $id
if(!$privateQA){@{table=$table;held=$beforeRelease;rest=$rest;rest2=$rest2}|ConvertTo-Json -Depth 5|Set-Content "$script:Repo\evidence\book-table-contact.json"}
Save-Eyes 'book-table-set-down'|Out-Null
if($privateQA){Write-Output "Table=$($table.tracking) held=$($beforeRelease.tracking) rest=$($rest2.tracking)"}
Review-Table 2
$drift=0;for($i=0;$i -lt 3;$i++){$drift+=[Math]::Pow(($rest.tracking[$i]-$rest2.tracking[$i]),2)}
Assert-Equal ($drift -lt .0001) $true 'Book settles without floating or jitter'
Assert-Equal ($rest2.tracking[1] -gt $table.tracking[1]+.10) $true 'Book rests on the tabletop above its centre'
if($privateQA){
 $edgeGap=$rest2.tracking[1]-$rest2.height/139.9825-$surface
 $radial=[math]::Sqrt([math]::Pow($rest2.tracking[0]-$table.tracking[0],2)+[math]::Pow($rest2.tracking[2]-$table.tracking[2],2))
 Write-Output "Table=rest clearance=$edgeGap radius=$radial coverUp=$($rest2.coverUp)"
 Assert-Equal ($rest2.ok -and $edgeGap -gt -.022 -and $edgeGap -lt .08 -and $radial -lt .30) $true 'Lower edge stays at the table or tray'
 Assert-Equal ($rest2.coverUp -gt .95) $true 'Closed guide is face up'
}
Save-Eyes 'book-table-set-down'|Out-Null
if($Showcase){return}
Send-Game 'save FC_QA_BookPlaced'|Out-Null;Start-Sleep -Seconds 1
Send-Game 'load FC_QA_BookPlaced'|Out-Null;Start-Sleep -Seconds 5
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Assert-Equal (Get-Native "player.GetItemCount $form") 0 'Loading placed book does not duplicate inventory copy'
Assert-Equal (Target $id).ok $true 'Placed book survives native save and load'
PickupBook $id
Assert-Equal (Get-Addon).nativeGrabRef $world 'Native grip picks up the same world reference'
MoveBook $id @(-.12,.85,-.4)
if($privateQA){
 Send-XR 'head to 0 1.1 0 0 -32 0 1000'
 Start-Sleep -Milliseconds 1200
}
Save-Eyes 'book-table-picked-up'|Out-Null
Send-XR 'btn x press 180';Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native "player.GetItemCount $form") 1 'Native X take returns book to inventory once'
Send-XR 'grip l 0';Start-Sleep -Milliseconds 200
Send-Game @("player.EquipItem $form",'player.SetWeaponOut 1')|Out-Null;Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).book.active $true 'Recovered book opens normally'
Assert-Equal (Get-Native "player.GetItemCount $form") 1 'Reopened book remains owned'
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
