. "$PSScriptRoot\runtime-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\TTWVR 1.1.6 - Compatibility Test\NVSE\Plugins\SeatedControls.dll'
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.6 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
# Compatibility run: keep final-eye snapshots; do not overwrite showcase takes.
function Start-Take {param($Name,$Seconds)}
function Mark {param($Label) Write-Output $Label}
function Finish-Take {}
function Stop-Take {}

function Wheel {Get-Content "$script:Session\vehicle-state.json" -Raw|ConvertFrom-Json}
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Clear_Access'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Park-Hands;Send-Game @('set GameHour to 11','player.SetWeaponOut 0')|Out-Null
$ground=Get-Native 'GetTerrainHeight -54000 -81000'
Get-Native ('Call (CompileScript "FCReadyPlace.txt") (StringToRef "FF002DC4") (-54000) (-81000) ('+($ground+20)+') (180)')|Out-Null
Send-Game @('player.SetPos X -54200','player.SetPos Y -81000',"player.SetPos Z $($ground+10)",'player.SetAngle Z 90')|Out-Null;Start-Sleep -Seconds 2
Send-Game 'sc_target FF002DC4'|Out-Null;$t=(Get-Content "$script:Session\target-probe.json" -Raw|ConvertFrom-Json).tracking
$a=Get-Addon;$x=$t[0];$y=$t[1]-1.15-$a.heightOffset;$z=$t[2]+.25
$yaw=[Math]::Atan2(-$x,-$z)*180/[Math]::PI;$pitch=[Math]::Atan2($y,[Math]::Sqrt($x*$x+$z*$z))*180/[Math]::PI
Send-XR @("head to 0 1.1 0 $yaw -5 0 900",'hand r aimtrim -40 0',"hand r grip pose 0 1.15 -.25 $yaw $($pitch+40) 0");Start-Sleep -Seconds 1
Send-XR 'btn a press 180';Start-Sleep -Seconds 2
Assert-Equal ((Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving) 3 'Normal pointed A boards Roadster'
Send-Game 'player.SetWeaponOut 0'|Out-Null
$w=Wheel;$yaw=[Math]::Atan2(-$w.center[0],-$w.center[2])*180/[Math]::PI
Send-XR @("head to 0 1.1 0 $yaw -20 0 1000","hand l grip rot $yaw 15 0","hand r grip rot $yaw 15 0",'thumbrest l on','thumbrest r on','touch l index on','touch r index on')
function Rim([double]$degrees,[int]$ms=900){
 $w=Wheel;$theta=$degrees*[Math]::PI/180
 for($hand=0;$hand -lt 2;$hand++){
  $sign=if($hand){1}else{-1};$side=if($hand){'r'}else{'l'};$state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$pose=if($hand){$state.handR.pos}else{$state.handL.pos};$p=@()
  for($j=0;$j -lt 3;$j++){$target=$w.center[$j]+$sign*([Math]::Cos($theta)*($w.right[$j]-$w.center[$j])+[Math]::Sin($theta)*($w.up[$j]-$w.center[$j]));$p+=($pose[$j]+$target-$w.palms[$hand][$j])}
  Send-XR ("hand {0} to grip {1:F5} {2:F5} {3:F5} {4:F3} 15 0 {5}" -f $side,$p[0],$p[1],$p[2],$yaw,$ms)
 }
 Start-Sleep -Milliseconds ($ms+200)
}
$script:events=[Collections.Generic.List[object]]::new();$take=if($env:FC_DRIVE_EXTERIOR -eq '1'){'current-roadster-contact'}else{'current-roadster-arcade'};Start-Take $take 100
try {
 Mark 'Take the wheel';Rim 0 1400;Rim 0 350
 Send-XR @('grip l .9','grip r .9');Start-Sleep -Seconds 1
 Assert-Equal ((Wheel).grabbed[0] -eq 1 -and (Wheel).grabbed[1] -eq 1) $true 'Both hands hold the visible rim'
 Mark 'Accelerate along the road'
 if($env:FC_DRIVE_EXTERIOR -eq '1'){
  $a=$yaw*[Math]::PI/180;$px=5*[Math]::Cos($a)+8*[Math]::Sin($a);$pz=-5*[Math]::Sin($a)+8*[Math]::Cos($a);$cy=[Math]::Atan2($px,$pz)*180/[Math]::PI
  Send-XR ("spectator pose {0:F4} 3.2 {1:F4} {2:F4} -13 0" -f $px,$pz,$cy)
 }
 Send-XR 'stick l 0 .5';Start-Sleep -Seconds 4
 Mark 'Physical steering';Rim 18 1500;Start-Sleep -Seconds 2;Rim -10 1600;Start-Sleep -Seconds 2;Rim 0 1500
 Save-Eyes 'ttr116-road-contact-moving'|Out-Null
 Mark 'Brake and stop';Send-XR 'stick l 0 -1';Start-Sleep -Milliseconds 400;Send-XR 'stick l 0 0';Start-Sleep -Seconds 3
 Save-Eyes 'ttr116-road-contact-stopped'|Out-Null
 if(Test-Path "$script:Session\road-fit.json"){Get-Content "$script:Session\road-fit.json"|Set-Content "$script:Repo\work\road-fit-check.json"}
 Send-XR 'spectator off'
 $a=Wheel;Start-Sleep -Seconds 1;$b=Wheel
 Assert-Equal ([Math]::Abs($b.position[0]-$a.position[0])+[Math]::Abs($b.position[1]-$a.position[1]) -lt 12) $true 'Roadster remains stopped'
 Mark 'Free a hand';Send-XR @('grip r 0',"hand r to grip .35 .75 -.15 $yaw 35 0 1200");Start-Sleep -Seconds 2
 Assert-Equal ((Wheel).grabbed[0] -eq 1 -and (Wheel).grabbed[1] -eq 0) $true 'Left hand stays on the wheel'
 Send-XR @('grip l 0','btn b press 180');Start-Sleep -Seconds 2
 Assert-Equal (Get-Native 'player.GetDead') 0 'Driver survives exit'
 Assert-Equal ((Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving) 0 'B leaves the vehicle normally'
 Mark 'Back on foot';Start-Sleep -Seconds 2;Finish-Take
}finally{Stop-Take;Send-XR 'spectator off'}
