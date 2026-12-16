function Open-ItemWheel([string]$h){
 Send-XR @('thumbrest l off','thumbrest r off');Start-Sleep -Milliseconds 120
 $other=if($h -eq 'l'){'r'}else{'l'}
 Send-XR @("thumbrest $other on");Start-Sleep -Milliseconds 180
 Send-XR @("thumbrest $h on");Start-Sleep -Milliseconds 90
 Send-XR @("thumbrest $h off");Start-Sleep -Milliseconds 110
 Send-XR @("thumbrest $h on");Start-Sleep -Milliseconds 180
 Send-XR @('thumbrest l off','thumbrest r off')
}
function Find-WheelItem([uint32]$form){
 for($page=0;$page -lt 8;$page++){
  $a=Get-Addon;$target=@($a.previews|Where-Object form -eq $form)|Select-Object -First 1
  if($target){return $target.slot}
  Send-XR @('btn a press 120');Start-Sleep -Milliseconds 350
 }
 throw 'Requested item missing from selector'
}
function Touch-WheelItem([int]$slot,[int]$hand=1){
 $h=if($hand){'r'}else{'l'}
 $side=if($hand){.45}else{-.45}
 Send-XR @("hand $h to grip $side .8 -.15 0 50 0 400");Start-Sleep -Milliseconds 550
 for($try=0;$try -lt 7;$try++){
  $a=Get-Addon;if($a.openHand -lt 0){break}
  $target=@($a.previews|Where-Object slot -eq $slot)[0].tracking
  $state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
  # Approach from the player's side of the chosen preview, then touch it.
  # A straight diagonal through the middle would correctly select the cap.
  if($try -lt 2){
   $toward=@(($state.head.pos[0]-$target[0]),($state.head.pos[1]+$a.heightOffset-$target[1]),($state.head.pos[2]-$target[2]))
   $length=[Math]::Sqrt($toward[0]*$toward[0]+$toward[1]*$toward[1]+$toward[2]*$toward[2])
   for($j=0;$j -lt 3;$j++){$target[$j]+=.22*$toward[$j]/$length}
  }
  $raw=if($hand){$state.handR.pos}else{$state.handL.pos}
  $pos=@();for($j=0;$j -lt 3;$j++){$pos+=($raw[$j]+$target[$j]-$a.selectorPalms[$hand][$j])}
  Send-XR @(("hand {3} to grip {0:F5} {1:F5} {2:F5} 0 50 0 350" -f $pos[0],$pos[1],$pos[2],$h));Start-Sleep -Milliseconds 500
 }
 Assert-Equal (Get-Addon).openHand -1 'Physical touch selects and closes the wheel'
 Start-Sleep -Milliseconds 1500
}
