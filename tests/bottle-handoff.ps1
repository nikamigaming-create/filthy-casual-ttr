. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -15 0','btn a press 180')
if(!$privateQA -or $env:FC_QA_INITIAL_SAVE -ne 'SC_QA_scope_autosave'){
 Send-Game @('load SC_QA_scope_autosave')|Out-Null;Start-Sleep -Seconds 6
}
for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.SetWeaponOut 0','set GameHour to 16.4','player.SetPos X -72500','player.SetPos Y 2000')|Out-Null
Start-Sleep -Seconds 2
function Mark-DrinkPose([bool]$GripReview=$false) {
 if($privateQA -and $env:FC_QA_STEREO -eq '1' -and ($env:FC_QA_BOTTLE_GRIP -eq '1') -eq $GripReview){
  [Diagnostics.Stopwatch]::GetTimestamp() | Add-Content -LiteralPath "$script:Session\bottle-poses.txt"
 }
}
function Compare-DrinkGrip($ref,[bool]$Latched) {
 if($env:FC_QA_BOTTLE_GRIP -ne '1'){return}
 if($Latched){
  Send-XR 'hand r to grip .105 .935 -.38 0 0 0 550'
  Start-Sleep -Milliseconds 970
 }
 $a=Get-Addon
 Assert-Equal $a.nativeGrabRef $ref 'Bottle stays in the same native grab'
 Assert-Equal $a.aidGripLatch $Latched 'Expected controller or automatic hold'
 if($a.menu -or $a.heldLocal.Count -ne 3){throw 'No tracked drink in gameplay'}
 Mark-DrinkPose $true
 Write-Host "Bottle hold $ref automatic=$Latched local=$($a.heldLocal -join ',')"
}
# The held item is read at two moments of a frame. At one it is where both eyes
# draw it, at the palm, and that place is steady. At the other gravity has moved
# it for as long as the frame lasted, and it is never drawn. Take the first.
function Get-HeldPlace($ref) {
 $place=$null
 $least=[double]::MaxValue
 foreach($n in 1..24){
  $next=Get-Addon
  if($next.nativeGrabRef -ne $ref -or !$next.aidGripLatch -or $next.menu -or $next.heldLocal.Count -ne 3){
   throw "Lost native grab while reading $ref"
  }
  $reach=Get-PlaceDistance $next.heldLocal @(0,0,0)
  if($reach -lt $least){$least=$reach;$place=@($next.heldLocal)}
  Start-Sleep -Milliseconds (Get-Random -Minimum 17 -Maximum 71)
 }
 return ,$place
}
function Get-PlaceDistance($a,$b) {
 $squared=0
 foreach($axis in 0..2){$squared+=[Math]::Pow($a[$axis]-$b[$axis],2)}
 return [Math]::Sqrt($squared)
}
function Measure-TurnedDrink($ref) {
 $start=Get-SimulatorState
 Send-XR @('hand r to grip .2 .85 -.4 0 55 0 900')
 Start-Sleep -Milliseconds 1850
 $end=Get-SimulatorState
 $hand=$end.handR
 if(!$hand.valid -or [Math]::Abs($hand.ypr[1]-55) -gt .1){throw 'Missing 55 degree right grip pose'}
 $sample=Get-Addon
 if($sample.nativeGrabRef -ne $ref -or !$sample.aidGripLatch -or $sample.menu -or $sample.heldLocal.Count -ne 3){
  throw "Lost native grab or gameplay tracking while rotating $ref"
 }
 Mark-DrinkPose
 if($env:FC_QA_STEREO -eq '1'){
  # Keep the first reading for the verdict. Observe the same unmoving hand
  # again to distinguish persistent displacement from frame jitter.
  $positions=@($sample.heldLocal -join ',')
  foreach($i in 1,2){
   $next=Get-Addon
   if($next.nativeGrabRef -ne $ref -or !$next.aidGripLatch -or $next.menu -or $next.heldLocal.Count -ne 3){
    throw "Lost native grab while holding $ref"
   }
   $positions+=($next.heldLocal -join ',')
  }
  Write-Host "Bottle hold $ref frames=$($end.frame-$start.frame) ms=$($end.uptimeMs-$start.uptimeMs) local=$($positions -join ' / ')"
 }
 $sample|Add-Member -Force -NotePropertyName heldPlace -NotePropertyValue (Get-HeldPlace $ref)
 return $sample
}
$poseFailures=@()
foreach($drink in '00032C75','000151A1','0001519E','00103B1E'){
 Send-Game @("player.AddItem $drink 1",'sc_aid')|Out-Null;Start-Sleep -Milliseconds 350
 Send-Game @("sc_pick $drink")|Out-Null;Start-Sleep -Milliseconds 1200
 $a=Get-Addon
 Assert-Equal $a.nativeGrabHand 1 'Drink uses the normal right hand'
 Assert-Equal $a.heldFood $true 'Bottled drink supports mouth consumption'
 # The native grip has its own translation when pitched. Compare the
 # full and empty at the same controller position and orientation.
 if($privateQA){$control=Measure-TurnedDrink $a.nativeGrabRef}
 Compare-DrinkGrip $a.nativeGrabRef $true
 Send-XR @('hand r to grip .45 .65 -.65 0 0 0 700');Start-Sleep -Milliseconds 950
 $full=$a.nativeGrabRef;$before=Get-Native "player.GetItemCount $drink"
 for($i=0;$i -lt 8;$i++){
  $a=Get-Addon
  if($a.mouthArmed -and $a.nativeGrabRef -eq $full){break}
  Start-Sleep -Milliseconds 125
 }
 if(!$a.mouthArmed -or $a.nativeGrabRef -ne $full){throw "Drink $drink did not arm away from the face"}
 for($i=0;$i -lt 5;$i++){
  $a=Get-Addon;if($a.heldFood -eq $false){break}
  $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
  $p=@();for($j=0;$j -lt 3;$j++){$p+=($s.handR.pos[$j]+$a.mouthTracking[$j]-$a.heldTracking[$j])}
  # In the stereo take, approach the lip of the 16 cm activation region.
  # The items regression still exercises the original deep approach.
  if($privateQA -and $env:FC_QA_STEREO -eq '1'){
   $p[2]-=.14
   $p[1]-=.04
  }
  # Finish both the reach (600 ms) and the mouth dwell (650 ms) before
  # issuing a correction. Otherwise we can redirect a hand mid-handoff.
  Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} 0 0 0 600" -f $p[0],$p[1],$p[2]));Start-Sleep -Milliseconds 1500
 }
 Start-Sleep -Milliseconds 1000
 $a=Get-Addon
 if(!$privateQA){$a|ConvertTo-Json -Depth 15|Set-Content "$script:Repo\work\vehicle-controls\empty-$drink.json"}
 Assert-Equal (Get-Native "player.GetItemCount $drink") $before 'Exactly the held drink consumed; bag unchanged'
 Assert-Equal ($a.emptyBottleRef -ne 0 -and $a.nativeGrabRef -eq $a.emptyBottleRef -and $a.aidGripLatch) $true 'Real empty bottle replaces consumed drink in the hand'
 if($a.menu){
  # Stock notifications suspend world updates. Verify ownership during the
  # dialog above and measure the relative pose once tracking resumes.
  $pausedRef=$a.nativeGrabRef
  for($i=0;$i -lt 4 -and $a.menu;$i++){
   $active=Get-Native 'GetActiveMenuMode'
   Write-Output "Drink notification: $drink active=$active"
   if($active -eq 1001){Send-Game 'MenuTapKey 28'|Out-Null}
   else{Send-XR @('btn a press 200')}
   Start-Sleep -Milliseconds 650
   $a=Get-Addon
  }
  if($a.menu -or !$a.aidGripLatch -or $a.nativeGrabRef -ne $pausedRef){throw "Did not return from drink notification with $drink in hand"}
 }
 $id=('{0:X8}' -f [uint32]$a.emptyBottleRef)
 Mark-DrinkPose
 $traceStart=@(Get-Content $script:GameLog).Count
 Send-Game @("sc_track_bottle $id")|Out-Null
 $expected=@{'00032C75'=0x5B6CE;'000151A1'=0x5B6CD;'0001519E'=0x22103;'00103B1E'=0x103B1B}[$drink]
 Assert-Equal $a.nativeGrabBase $expected 'Held reference has the correct empty-bottle base'
 Write-Output "Replacement pose: $drink position=$($a.emptyPoseError) rotation=$($a.emptyRotationError) menu=$($a.menu)"
 $poseOK=$null -ne $a.emptyPoseError -and $null -ne $a.emptyRotationError -and $a.emptyPoseError -lt .75 -and $a.emptyRotationError -lt .06
 try { Assert-Equal $poseOK $true "Replacement preserves the original hand-relative bottle pose for $drink" }
 catch { $poseFailures+="$drink ($($a.emptyPoseError), $($a.emptyRotationError))" }
 if($privateQA){
  $turned=Measure-TurnedDrink $a.emptyBottleRef
  $distance=Get-PlaceDistance $control.heldPlace $turned.heldPlace
  Write-Output "Turned pose: $drink position=$distance rotation=$($turned.emptyRotationError) full=($($control.heldPlace)) empty=($($turned.heldPlace))"
  $turnOK=$distance -lt .75 -and $null -ne $turned.emptyRotationError -and $turned.emptyRotationError -lt .06
  try{Assert-Equal $turnOK $true "The same empty bottle follows the moving and rotated hand for $drink"}
  catch{$poseFailures+="$drink rotation ($distance, $($turned.emptyRotationError))"}
 }else{
  Send-XR @('hand r to grip .2 .85 -.4 0 55 0 900');Start-Sleep -Milliseconds 1100
 }
 # The continuous composed stereo run already has both eyes here. Avoid
 # blocking its frame submission on eight additional PNG readbacks.
 if(!$privateQA -or $env:FC_QA_STEREO -ne '1'){Save-Eyes "empty-bottle-$drink"}
 for($i=0;$i -lt 4 -and (Get-Native 'MenuMode');$i++){Send-XR @('btn a press 150');Start-Sleep -Milliseconds 450}
 Compare-DrinkGrip $a.emptyBottleRef $true
 Send-XR @('grip r 1');Start-Sleep -Milliseconds 250
 Assert-Equal (Get-Addon).aidGripLatch $false 'Squeeze returns the empty to normal native grip'
 Compare-DrinkGrip $a.emptyBottleRef $false
 Send-XR @('hand r to grip .6 1 -.8 50 30 0 500','grip r squeeze 250');Start-Sleep -Milliseconds 950
 Assert-Equal (Get-Addon).nativeGrabRef 0 'Native hand ownership released'
 Start-Sleep -Milliseconds 1700
 $samples=@(Get-Content $script:GameLog | Select-Object -Skip $traceStart | Select-String -Pattern ('BOTTLE POSE ref='+$id+' held=0 root=([^ ]+) ([^ ]+) ([^ ]+)') | ForEach-Object { $_.Matches[0].Groups[1..3].Value -join ',' })
 Assert-Equal (@($samples|Select-Object -Unique).Count -gt 8) $true 'Visible released bottle follows native physics continuously'
 if(!$privateQA -or $env:FC_QA_STEREO -ne '1'){Save-Eyes "empty-bottle-released-$drink"}
 Park-Hands
}

# The game log is replaced by the next launch. Keep the held-bottle rows for a failed pose.
if($poseFailures.Count -and $privateQA){
 Select-String -LiteralPath $script:GameLog -Pattern 'BOTTLE HOLD|EMPTY BOTTLE|Aid grip|NATIVE AID|DRINK placed' | ForEach-Object { $_.Line } | Set-Content "$script:Repo\build\port-sim\bottle-trace.txt" -Encoding utf8
}
& python "$PSScriptRoot\check-bottle-release-trace.py" $script:GameLog --families 4
if($LASTEXITCODE -ne 0){throw 'Rendered bottle trajectory diverged from native physics'}

if($poseFailures.Count){throw ("Replacement pose errors for "+($poseFailures -join ', '))}
