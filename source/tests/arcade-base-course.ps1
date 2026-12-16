. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Native_Verified'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 400}
Park-Hands
$z=Get-Native 'GetTerrainHeight -54000 -81000'
Get-Native ('Call (CompileScript "FCReadyPlace.txt") (StringToRef "FF002DC4") (-54000) (-81000) ('+($z+30)+') (180)')|Out-Null
Send-Game @('player.SetPos X -54000','player.SetPos Y -80800',"player.SetPos Z $($z+10)",'player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Get-Native 'Call (CompileScript "FCVehicleTest.txt") "FF002DC4" 1'|Out-Null
Start-Sleep -Seconds 3
Assert-Equal ((Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving) 3 'Native driving state for handling course'
function Drive {Get-Content "$script:Session\arcade-drive.json" -Raw|ConvertFrom-Json}
function Wheel {Get-Content "$script:Session\vehicle-state.json" -Raw|ConvertFrom-Json}
$trace=[Collections.Generic.List[object]]::new()
$start=[DateTime]::UtcNow
foreach($phase in @(@('accelerate',0,1,50),@('turn',.35,.8,15),@('brake-reverse',0,-1,45),@('release',0,0,35))){
 Send-XR "stick l $($phase[1]) $($phase[2])"
 for($i=0;$i -lt $phase[3];$i++){
  Start-Sleep -Milliseconds 100
  try{$trace.Add([ordered]@{seconds=([DateTime]::UtcNow-$start).TotalSeconds;phase=$phase[0];drive=(Drive);wheel=(Wheel)})}catch{}
 }
 $d=Drive;$w=Wheel
 Write-Output "$($phase[0]): simulated speed=$($d.speedMps), contacts=$($d.wheelHits), position=$($w.position -join ',')"
}
Send-XR 'stick l 0 0'
$trace|ConvertTo-Json -Depth 9|Set-Content "$script:Repo\work\arcade-base-course.json"
Save-Eyes 'arcade-base-course'|Out-Host
Send-XR 'btn b press 180';Start-Sleep -Seconds 2
Assert-Equal ((Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving) 0 'Native B exit after handling course'
