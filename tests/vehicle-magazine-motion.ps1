. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load SC_QA_scope_autosave')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.SetGhost 1')|Out-Null
Send-Game @('player.SetWeaponOut 0','set GameHour to 12','player.SetPos X -72500','player.SetPos Y 2000','player.SetAngle Z 0')|Out-Null;Start-Sleep -Seconds 2
$car=Get-Native 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00E6BC") 1 300 0'
Assert-Equal ($car -ne 0) $true 'Native roadster spawned from original car mod'
$id=('{0:X8}' -f $car)
$fn='Call (CompileScript "FCVehicleTest.txt") "'+$id+'" '
Get-Native ($fn+'4')|Write-Output
Get-Native ($fn+'5')|Write-Output
Get-Native ($fn+'3')|Write-Output
Start-Sleep -Seconds 2
$a=Get-Addon
$rx=$a.nativeGripPoints[1][0]-$a.nativeGripPoints[0][0];$ry=$a.nativeGripPoints[1][1]-$a.nativeGripPoints[0][1]
$heading=[Math]::Atan2(-$ry,$rx)*180/[Math]::PI
Get-Native ('Call (CompileScript "FCVehicleAlign.txt") "'+$id+'" '+$heading.ToString('F3',[Globalization.CultureInfo]::InvariantCulture))|Write-Output
Start-Sleep -Milliseconds 500
Get-Native ($fn+'1')|Write-Output
$boardDeadline=[DateTime]::UtcNow.AddSeconds(15)
do {
 Start-Sleep -Milliseconds 200
 $boardState=Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json
}while($boardState.driving -ne 3 -and [DateTime]::UtcNow -lt $boardDeadline)
Assert-Equal ((Get-Content "$script:Session\vehicle-probe.json" -Raw|ConvertFrom-Json).driving) 3 'Native vehicle driving state entered'

Send-Game @('player.AddItem 0000434F 1','player.AddItem 00004241 100','sc_weapons')|Out-Null
Start-Sleep -Milliseconds 300
Send-Game @('sc_pick 0000434F')|Out-Null;Start-Sleep -Seconds 1
if(!(Get-Addon).manualReload){Send-Game @('sc_reload')|Out-Null}
Send-XR @('input clear','hand r grip pose .30 .95 -.45 0 55 0','hand l grip pose -.35 .8 -.3 -4 55 -6')
Send-Game @('player.SetCurrentAmmoRounds 6')|Out-Null;Start-Sleep -Milliseconds 500
Send-XR @('btn a press 180');Start-Sleep -Seconds 1
Assert-Equal (Get-Addon).pouch.installedMode 4 'Vehicle native ejection opens magazine well'
for($i=0;$i -lt 3;$i++){
 $a=Get-Addon;$sim=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 Assert-Equal $a.insertion.pouchValid $true 'Vehicle native pouch target valid'
 $p=@();for($j=0;$j -lt 3;$j++){$p+=($sim.handL.pos[$j]+$a.insertion.pouchTarget[$j]-$a.nativeGripTracking[0][$j])}
 Send-XR @(("hand l to grip {0:F5} {1:F5} {2:F5} -4 55 -6 400" -f $p[0],$p[1],$p[2]));Start-Sleep -Milliseconds 600
}
Send-XR @('grip l 1');Start-Sleep -Milliseconds 600
Assert-Equal (Get-Addon).pouch.installedMode 2 'Vehicle native pouch grip holds magazine'
Send-XR @('hand l to grip -.28 .8 -.32 -4 55 -6 600');Start-Sleep -Milliseconds 800
$baseline=Get-Addon
function HeldOffset($a){return @(0..2|ForEach-Object {$a.insertion.held[$_]-$a.nativeGripTracking[0][$_]})}
$baseOffset=HeldOffset $baseline
$trace=[Collections.Generic.List[object]]::new()
try {
 foreach($phase in 'stationary','straight','turning'){
  if($phase -eq 'straight'){Send-XR @('stick l 0 .45')}
  if($phase -eq 'turning'){Send-XR @('stick l .4 .45')}
  for($i=0;$i -lt 6;$i++){
   Start-Sleep -Milliseconds 160
   $a=Get-Addon;$offset=HeldOffset $a;$error=0
   for($j=0;$j -lt 3;$j++){$error+=[Math]::Pow($offset[$j]-$baseOffset[$j],2)}
   $trace.Add([ordered]@{phase=$phase;errorMetres=[Math]::Sqrt($error);offset=$offset;heldMode=$a.pouch.installedMode;seatContext=$a.seatContext})
  }
 }
}finally{Send-XR @('stick l 0 0');$trace|ConvertTo-Json -Depth 8|Set-Content "$script:Repo\work\vehicle-magazine-motion.json"}
Assert-Equal (@($trace|Where-Object {$_.heldMode -ne 2 -or $_.seatContext -ne 1}).Count) 0 'Magazine stays natively held in the car throughout motion'
$max=($trace|Measure-Object errorMetres -Maximum).Maximum
Assert-Equal ($max -lt .03) $true ('Magazine contact remains within 3 cm of stationary offset; measured '+$max)
Get-Native ($fn+'2')|Out-Null
