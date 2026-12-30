param([switch]$Impact,[ValidateRange(0,3)][int]$Take=0)
. "$PSScriptRoot/runtime-helpers.ps1"
function Place-Fixture([string]$id,[double]$x,[double]$y,[double]$z,[double]$yaw){
    $expr='Call (CompileScript "FCQACoursePlace.txt") "{0}" ({1:F2}) ({2:F2}) ({3:F2}) ({4:F2})' -f $id,$x,$y,$z,$yaw
        Assert-Equal (Get-Native $expr) 1 "Course fixture placed"
    $placedX=Get-Native ('Call (CompileScript "FCQACoursePosition.txt") (StringToRef "'+$id+'") 0')
    Assert-Equal ([Math]::Abs($placedX-$x) -lt 8) $true "Course prop $id placed at requested X"
}
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0')
if($Take -le 1 -or $env:FC_CRASH_TAKE){Start-Sleep -Seconds 10}
Send-Game 'load FC_TTR_Cars_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0','set GameHour to 12')|Out-Null
Assert-Equal (Get-Native 'player.IsInInterior') 0 'Goodsprings course is outdoors'
for($tries=0;$tries -lt 5 -and (Get-Addon).menu;$tries++){Send-Game 'CloseAllMenus'|Out-Null; Start-Sleep -Milliseconds 700}
Assert-Equal (Get-Addon).menu 0 'World simulation is active'
$expected=@(Get-Content 'D:/TTWVR/MO2/profiles/FC Showcase VR/plugins.txt' | Where-Object {$_ -and !$_.StartsWith('#')})
Assert-Equal (Get-Native 'GetNumLoadedMods') $expected.Count 'Live game matches the play profile plugin count'
foreach($plugin in $expected){Assert-Equal (Get-Native ('IsModLoaded "'+$plugin.TrimStart('*')+'"')) 1 "Loaded $plugin"}
foreach($plugin in 'EnclaveCommanderNV.esm','Wasteland Forts.esm','Pool Table Minigame.esp','Player Vertibird.esm','Filthy Casual Bighorner Tack.esp'){
 Assert-Equal (Get-Native ('IsModLoaded "'+$plugin+'"')) 0 "Absent in the live game: $plugin"
}
Park-Hands
if($Take){
 . "$PSScriptRoot/filthy-feature-ui-helpers.ps1"
 Open-General
 Row 'Hands and movement'
 $level=@('','NORMAL','HEAVY','INSANE')[$Take]
 $idx=[Array]::IndexOf(@((Page).labels),'Crash strength')
 if($idx -lt 0){throw 'Missing crash setting'}
 for($i=0;$i -lt 3 -and (Page).values[$idx] -ne $level;$i++){Row 'Crash strength'}
 Assert-Equal (Page).values[$idx] $level 'Crash strength selected in FILTHY'
 Save-Eyes ('crash-strength-'+$level.ToLowerInvariant()) | Out-Null
 Send-Game 'CloseAllMenus'|Out-Null
 Start-Sleep -Milliseconds 500
}
$x=Get-Native 'player.GetPos X'
$y=Get-Native 'player.GetPos Y'
$floor=Get-Native 'player.GetPos Z'
$car=Get-Native 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00E6BC") 1 120 0'
$id='{0:X8}' -f [int]$car
$ramp=Get-Native 'player.PlaceAtMe WastelandRoadRamp512Str01 1 400 0'
$rampID='{0:X8}' -f [int]$ramp
# The native road mesh rises along -X, from Z=-246 to +266. Start at its low end.
Place-Fixture $rampID ($x-1400) $y ($floor+265) 0
Place-Fixture $id $x $y ($floor+42) 270
$target=Get-Native 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00D802") 1 250 0'
$targetID='{0:X8}' -f [int]$target
$targetX=if($Impact){$x-1350}else{$x-4350}
$targetFloor=Get-Native ("GetTerrainHeight ({0:F2}) ({1:F2})" -f $targetX,$y)
if($Impact){
 # Park broadside across the centreline, on the road surface halfway uphill.
 $targetFloor=$floor+290
}
Place-Fixture $targetID $targetX $y ($targetFloor+6) 0
Get-Native ('player.AuxiliaryVariableSetRef "*FCGlassProbe" (StringToRef "'+$targetID+'")')|Out-Null
$fn='Call (CompileScript "FCVehicleTest.txt") "'+$id+'" '
Get-Native ($fn+'3')|Out-Null
Get-Native ('Call (CompileScript "FCVehicleAlign.txt") "'+$id+'" 270')|Out-Null
Send-Game 'CloseAllMenus'|Out-Null
Start-Sleep -Seconds 1
$start=[datetime]::UtcNow
Get-Native ($fn+'1')|Out-Null
$deadline=$start.AddSeconds(12)
do {
 Start-Sleep -Milliseconds 150
 try {$d=Get-Content "$script:Session/arcade-drive.json" -Raw|ConvertFrom-Json}catch{}
}until(($d.car -eq ([uint32]([int64]$car -band 4294967295L)) -and (Get-Item "$script:Session/arcade-drive.json").LastWriteTimeUtc -gt $start) -or [datetime]::UtcNow -gt $deadline)
Assert-Equal ($d.pid -eq (Get-Addon).pid -and $d.car -eq ([uint32]([int64]$car -band 4294967295L))) $true 'Arcade Roadster drives the course'
$glass=Get-Content "$script:Session/vehicle-glass.json" -Raw|ConvertFrom-Json
Assert-Equal $glass.panes.Count 8 'Target sedan has eight native glass panes'
$readX='Call (CompileScript "FCQACoursePosition.txt") (StringToRef "'+$targetID+'") 0'
if($Take){
 . "$PSScriptRoot/roadside-eyebot.ps1"
 Start-RoadsideCamera $Take $targetX $y $targetFloor
}
$parkedX=Get-Native $readX
$samples=[Collections.Generic.List[object]]::new()
$timer=[Diagnostics.Stopwatch]::StartNew()
try{
 Send-XR 'trigger r 1'
 $duration=if($Take){5.8}else{9}
 $onGas=$true
 while($timer.Elapsed.TotalSeconds -lt $duration){
  if($Take -and $onGas -and $timer.Elapsed.TotalSeconds -gt 3.6){Send-XR 'trigger r 0';$onGas=$false}
  Start-Sleep -Milliseconds 65
  try {
   $d=Get-Content "$script:Session/arcade-drive.json" -Raw|ConvertFrom-Json -ErrorAction Stop
   $w=Get-Content "$script:Session/vehicle-state.json" -Raw|ConvertFrom-Json -ErrorAction Stop
   if($w.car -eq $d.car){$samples.Add([pscustomobject]@{t=$timer.Elapsed.TotalSeconds; x=$w.position[0]; y=$w.position[1];z=$d.rootZ;contacts=$d.wheelHits;speed=$d.speedMps})}
  }catch{}
 }
}finally{Send-XR @('trigger r 0','input clear')}
if($Take){Stop-RoadsideCamera $Take}
$endX=Get-Native $readX
$traceName=if($Impact){'roadster-impact-current.json'}else{'roadster-ramp-current.json'}
$samples |ConvertTo-Json |Set-Content (Join-Path "$script:Repo/work" $traceName)
$glassAfter=Get-Content "$script:Session/vehicle-glass.json" -Raw|ConvertFrom-Json
$peak=($samples | Measure-Object speed -Maximum).Maximum
$air=@($samples|Where-Object {$_.contacts -eq 0})
$lift=($samples|Measure-Object z -Maximum).Maximum-$samples[0].z
Write-Output ("Course: peak {0:F1} m/s, climb {1:F1} units, {2} unsupported samples, broken windows {3} -> {4}" -f $peak,$lift,$air.Count,$glass.broken,$glassAfter.broken)
if($Impact){
 Assert-Equal ($peak -gt 8 -and $samples[0].x-$samples[-1].x -gt 400) $true 'Roadster approached the parked sedan at speed'
 Assert-Equal ($glassAfter.broken -gt $glass.broken -and @($glassAfter.panes|Where-Object hidden -eq 1).Count -gt 0) $true 'Moving Roadster broke a target sedan pane'
 $push=$parkedX-$endX
 Write-Output ("Parked sedan displacement along impact: {0:F1} world units" -f $push)
 Assert-Equal ($push -gt 12) $true 'Struck sedan moved in the impact direction'
 if($Take){
  [ordered]@{level=$level;vehicle=$id;target=$targetID;peak=$peak;pushUnits=$push;windowsBefore=$glass.broken;windowsAfter=$glassAfter.broken} | ConvertTo-Json | Set-Content "$script:roadFilm/result-$Take.json"
 }
 if($Take -eq 3){
  Get-Native ($fn+'2')|Out-Null
  Start-Sleep -Seconds 1
  Open-General
  Row 'Hands and movement'
  Row 'Crash strength'
  Assert-Equal (Page).values[2] 'NORMAL' 'Insane cycles back to Normal'
  Button 7126
  Start-Sleep -Milliseconds 450
  Save-Eyes 'crash-eyebot-controls' | Out-Null
 }
 return
}
Assert-Equal ($peak -gt 15 -and $samples[0].x-$samples[-1].x -gt 1200) $true 'Accelerated uphill under ordinary throttle'
# Isolate the first flight; the run continues over uneven ground after landing.
$airStart=-1;$touchdown=-1
for($i=1;$i -lt $samples.Count;$i++){
 if($airStart -lt 0){
  if($samples[$i-1].contacts -eq 0 -and $samples[$i].contacts -eq 0){$airStart=$i-1}
 }elseif($samples[$i-1].contacts -ge 2 -and $samples[$i].contacts -ge 2){$touchdown=$i;break}
}
Assert-Equal ($airStart -ge 0 -and $lift -gt 180) $true 'Roadster leaves the end of the native ramp'
Assert-Equal ($touchdown -gt $airStart -and $samples[$touchdown].z -lt $samples[$airStart].z-20) $true 'Roadster descends and regains road support'
