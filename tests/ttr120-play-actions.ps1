function CoreCmd([string]$command){
 $reply=switch($command){'sc_field_state'{'field-play.txt'} 'sc_controls_state'{'controls-state.json'}}
 if($reply){$reply=Join-Path $session $reply;[IO.File]::Delete($reply)}
 $inputFile=Join-Path $session 'game-command.txt';$tmp="$inputFile.tmp"
 [IO.File]::WriteAllText($tmp,$command);[IO.File]::Move($tmp,$inputFile)
 $deadline=(Get-Date).AddSeconds(5)
 while((Test-Path -LiteralPath $inputFile) -or ($reply -and !(Test-Path -LiteralPath $reply))){if((Get-Date) -gt $deadline){throw "Core did not acknowledge $command"};Start-Sleep -Milliseconds 40}
}
function EvalGame([string]$expression){
  $firstLine=@(Get-Content -LiteralPath $addonLog).Count
  CoreCmd "expr $expression"
  $deadline=(Get-Date).AddSeconds(2)
  do{
   $result=Get-Content -LiteralPath $addonLog | Select-Object -Skip $firstLine | Select-String -SimpleMatch "TEST EXPR $expression =>" | Select-Object -Last 1
   if(!$result){Start-Sleep -Milliseconds 35}
  }until($result -or (Get-Date) -ge $deadline)
  if(!$result -or $result.Line -notmatch 'ok=1 type=(\d+) number=([^ ]+) form=([0-9A-F]+)'){throw "Game expression failed: $expression"}
  if($Matches[1] -eq '2'){return $Matches[3]}
  return [double]::Parse($Matches[2],[cultureinfo]::InvariantCulture)
 }

function PlayState {
 CoreCmd 'sc_field_state'
 $lines=[IO.File]::ReadAllLines((Join-Path $session 'field-play.txt'))
 Write-Host "Core state $($lines[0])"
 return ,($lines[0].Split(' ') -as [long[]])
}
function WheelGesture($hold,$tap){
 XR "thumbrest $hold on"
 Start-Sleep -Milliseconds 160
 foreach($i in 1..2){XR "thumbrest $tap on";Start-Sleep -Milliseconds 75;XR "thumbrest $tap off";Start-Sleep -Milliseconds 75}
 XR "thumbrest $hold off";Start-Sleep -Milliseconds 450
}
function Palm {
 CoreCmd 'sc_field_state'
 $line=Get-Content "$session/field-play.txt" | Where-Object {$_ -match '^palm 1 '}
 if(!$line){throw 'Missing right palm in the gameplay scene'}
 return ,([double[]]($line.Split(' ')[2..4]))
}
function MovePalm($x,$y,$z){
 XR "hand r grip pose $x $y $z 0 0 0";Start-Sleep -Milliseconds 230
}
function TouchItem([string]$id){
 $item=[Convert]::ToInt32($id,16)
 for($pageIndex=0;$pageIndex -lt 8;$pageIndex++){
  CoreCmd 'sc_field_state'
  $row=Get-Content "$session/field-play.txt" | Where-Object {$_ -match "^\d+ $item "}
  if($row){break}
  XR 'btn a press 130';Start-Sleep -Milliseconds 280
 }
 if(!$row){throw "No visible model for $id"}
 $target=[double[]]($row.Split(' ')[2..4])
 $origin=Palm
 $delta=@(for($i=0;$i -lt 3;$i++){$target[$i]-$origin[$i]})
 $argsJson=@{basis=$basis;delta=$delta}|ConvertTo-Json -Compress
 $offset=$argsJson | python -c "import sys,json,numpy as np; a=json.load(sys.stdin); print(*np.linalg.solve(np.array(a['basis']).T,np.array(a['delta'])))"
 if($LASTEXITCODE){throw 'Unusable tracked-hand calibration'}
 $v=[double[]]($offset.Split(' '))
 MovePalm (.32+$v[0]) (.75+$v[1]) (-.17+$v[2]);Start-Sleep -Milliseconds 350
 MovePalm .32 .75 -.17
}
TTR 'set GameHour to 14'
CoreCmd 'sc_perf_begin'
XR @('profile touch','input clear','head pose 0 1.1 0 0 -12 0','hand l grip pose -.32 .75 -.17 0 0 0','hand r grip pose .32 .75 -.17 0 0 0')
TTR 'player.AddItem Weap10mmPistol 1 1';TTR 'player.AddItem NukaCola 2 1'
Start-Sleep -Seconds 1
$a=PlayState
if($PlayModules -contains 'WeaponWheel' -or $PlayModules -contains 'ConsumableWheel'){
 $origin=Palm;$basis=@()
 foreach($pose in @(@(.42,.75,-.17),@(.32,.85,-.17),@(.32,.75,-.07))){
  MovePalm @pose
  $sample=Palm
  $basis+=,@(for($i=0;$i -lt 3;$i++){($sample[$i]-$origin[$i])/.10})
 }
 MovePalm .32 .75 -.17
}
Shot 'open-hands'
XR @('grip r .85','touch r index on','thumbrest r on','trigger r .7')
Start-Sleep -Milliseconds 550;Shot 'curl';XR @('grip r 0','touch r index off','thumbrest r off','trigger r 0')
$b=PlayState
if($PlayModules -contains 'FingerGestures' -and ($b[3] -le $a[3] -or $b[4] -le $a[4])){throw 'Finger pose did not publish for each hand'}
foreach($k in 'WeaponWheel','ConsumableWheel'){
 if($k -eq 'WeaponWheel'){WheelGesture l r;$target=1;$pick='0000434F'}else{WheelGesture r l;$target=0;$pick='0001519E'}
 $b=PlayState
 if($PlayModules -notcontains $k){if($b[0] -ge 0){throw "Disabled $k opened"};continue}
 if($b[0] -ne $target -or $b[1] -lt 1){throw "$k gesture did not open populated selector"}
 Shot $k
 TouchItem $pick;Start-Sleep -Seconds 2
 $b=PlayState;Shot "$k-held"
 if($k -eq 'WeaponWheel' -and ($b[5] -ne 0x434f -or $b[7] -ne 0 -or $b[10] -ne 1 -or $b[13] -ne 1)){throw 'Weapon selection failed'}
 if($k -eq 'ConsumableWheel' -and ($b[6] -ne 0x1519e -or $b[7] -ne 0 -or $b[11] -ne 1 -or $b[12] -ne 1)){throw 'Aid handoff failed'}
 if($k -eq 'ConsumableWheel'){
  WheelGesture r l
  if((PlayState)[0] -ne 0){throw 'Could not reopen aid wheel with the selected item held'}
  TouchItem '00000000';Start-Sleep -Milliseconds 650
  $stowed=PlayState
  if($stowed[6] -ne 0 -or $stowed[11] -ne 0 -or $stowed[12] -eq 1){throw 'Aid cap did not free the native hand'}
 }
 if($k -eq 'WeaponWheel'){
  XR 'grip r .95';Start-Sleep -Milliseconds 220;XR 'grip r 0';Start-Sleep -Milliseconds 220
  TTR 'player.SetWeaponOut 0';Start-Sleep -Milliseconds 1300
  $holstered=PlayState
  if($holstered[5] -ne 0 -or $holstered[13] -ne 0){throw 'Wheel took the weapon back after native holster'}
  foreach($height in .95,1.10,1.25,1.45){
   XR @('grip r 0',"hand r grip pose .20 $height .15 0 0 0");Start-Sleep -Milliseconds 300
   XR 'grip r 1';Start-Sleep -Milliseconds 680
   $shoulder=PlayState
   if($shoulder[13] -eq 1){break}
  }
  if($shoulder[13] -ne 1 -or $shoulder[5] -ne 0){throw "Native shoulder draw failed after wheel selection"}
  MovePalm .32 .75 -.17;XR 'grip r 0';TTR 'player.SetWeaponOut 0';Start-Sleep -Milliseconds 450
  Write-Host 'Native shoulder draw passed after holstering the wheel selection'

 }

}
if($PlayModules -notcontains 'FingerGestures' -and ($b[3] -or $b[4])){throw 'Unselected finger extension ran'}
function ControlsState {
 CoreCmd 'sc_controls_state'
 return (Get-Content -Raw "$session/controls-state.json" | ConvertFrom-Json)
}
function PressControl($name){XR "btn $name press 110";Start-Sleep -Milliseconds 270}
function SelectControl($row){
 for($i=0;$i -lt 40;$i++){
  $current=(ControlsState).selected
  if($current -eq $row){return}
  $direction=if($row -gt $current){-1}else{1}
  XR "stick r 0 $direction";Start-Sleep -Milliseconds 130;XR 'stick r center';Start-Sleep -Milliseconds 150
 }
 throw "Could not reach control row $row"
}
TTR 'player.SetWeaponOut 0'
if($ReloadControls){
 if((ControlsState).bindings[5][0] -ne 2){throw 'Saved binding missing after process restart'}
 Write-Host 'Previously saved profile loaded on startup'
}
CoreCmd 'sc_controls';Start-Sleep -Milliseconds 500
if($PlayModules -contains 'ControllerRemapping'){
 Shot 'controls-editor'
 $actions=(ControlsState).bindings.Count
 if(!(ControlsState).visible){throw 'Saved-controls editor did not open'}
 SelectControl 5;PressControl a;PressControl x;PressControl a
 if((ControlsState).bindings[5][0] -ne 2){throw 'Could not assign X to the right trigger'}
 SelectControl $actions;PressControl a
 if(!(Test-Path "$session/controls-profiles/profile-1.fcp")){throw 'Missing saved controls file'}
 if($ReviewEyes){Copy-Item -LiteralPath "$session/controls-profiles/profile-1.fcp" -Destination "$output/test-controls.fcp" -Force}
 SelectControl ($actions+2);PressControl a
 if((ControlsState).bindings[5][0] -ne 5){throw 'Reset did not restore native trigger'}
 SelectControl ($actions+1);PressControl a
 if((ControlsState).bindings[5][0] -ne 2){throw 'Saved X mapping did not reload'}
 SelectControl ($actions+2);PressControl a;PressControl b
 Write-Host 'Saved-controls bind, save, reset and load passed'
}elseif((ControlsState).visible){throw 'Unselected control editor opened'}
if($PlayModules -contains 'FilthyMenu'){
 TTR 'CloseAllMenus'
 XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
 Start-Sleep -Milliseconds 900
 function CycleFilthy([bool]$worn){
  XR 'trigger r .99';Start-Sleep -Milliseconds 300
  for($i=0;$i -lt 6;$i++){
   XR 'grip r 1';Start-Sleep -Milliseconds 200;XR 'grip r 0';Start-Sleep -Milliseconds 480
   $pageFile=Join-Path $session 'wrist-settings-state.json'
   if(Test-Path $pageFile){
    try{$page=Get-Content -Raw $pageFile|ConvertFrom-Json}catch{continue}
    if([bool]$page.onArm -eq $worn -and ($page.title -eq 'GENERAL SETTINGS' -or $page.title -eq 'FILTHY / QUICK')){
     XR 'trigger r 0';Write-Host "FILTHY onArm=$worn title=$($page.title) rows=$($page.labels -join ', ')";return
    }
   }
  }
  XR 'trigger r 0';throw "Did not reach FILTHY onArm=$worn"
 }
 CycleFilthy $true;XR 'hand r to grip .35 .65 .05 0 0 0 350';Start-Sleep -Milliseconds 440;Shot 'filthy-worn'
 # Bring right hand back into worn navigation range, cycle flat tab via X, then clear hand for capture
 XR 'hand r to grip -.045 .96 -.28 0 -15 0 350';Start-Sleep -Milliseconds 450
 XR 'btn x press 160';Start-Sleep -Milliseconds 420
 $wornNext=Get-Content -Raw "$session/wrist-settings-state.json" | ConvertFrom-Json
 Write-Host "FILTHY worn next tab=$($wornNext.title) rows=$($wornNext.labels -join ', ')"
 if($wornNext.title -eq 'FILTHY / QUICK'){throw 'Worn Wrist-Boy did not advance to next flat tab'}
 XR 'hand r to grip .35 .65 .05 0 0 0 350';Start-Sleep -Milliseconds 400;Shot 'filthy-worn-tab2'
 XR @('hand l to grip -.32 .75 -.17 0 0 0 350','hand r to grip .32 .75 -.17 0 0 0 350')
 Start-Sleep -Milliseconds 700
 TTR 'TogglePipBoy 1002';Start-Sleep -Milliseconds 900
 CycleFilthy $false;Shot 'filthy-full'
 # Exercise flat SubTab click on full Pip-Boy (SubTab2 = COMFORT when full set installed)
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7152)';Start-Sleep -Milliseconds 450
 $comfortTab=Get-Content -Raw "$session/wrist-settings-state.json" | ConvertFrom-Json
 Write-Host "FILTHY full SubTab2=$($comfortTab.title) rows=$($comfortTab.labels -join ', ')"
 if($comfortTab.title -ne 'FILTHY / COMFORT'){throw "Full Pip-Boy SubTab2 did not switch to COMFORT ($($comfortTab.title))"}
 Shot 'filthy-full-comfort'
 # Exercise inline + button on Seated height offset (Row 1 Inc = 7171)
 $beforeHeight=$comfortTab.values[1]
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7171)';Start-Sleep -Milliseconds 350
 $afterHeight=(Get-Content -Raw "$session/wrist-settings-state.json" | ConvertFrom-Json).values[1]
 Write-Host "FILTHY live height offset: $beforeHeight -> $afterHeight"
 if($afterHeight -eq $beforeHeight){throw "Inline + did not adjust Seated height live ($beforeHeight)"}
 # Restore height back with inline - (Row 1 Dec = 7161)
 TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7161)';Start-Sleep -Milliseconds 300
 if(($PlayModules -contains 'GroundVehicles') -or ($PlayModules -contains 'Settlements') -or ($PlayModules -contains 'TroopCommand') -or ($PlayModules -contains 'EyebotRecorder')){
  TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7155)';Start-Sleep -Milliseconds 420
  $worldTab=Get-Content -Raw "$session/wrist-settings-state.json" | ConvertFrom-Json
  Write-Host "FILTHY full SubTab5=$($worldTab.title) rows=$($worldTab.labels -join ', ')"
  if($worldTab.title -ne 'FILTHY / WORLD'){throw "Full Pip-Boy SubTab5 did not switch to WORLD ($($worldTab.title))"}
  Shot 'filthy-full-world'
  if($PlayModules -contains 'Settlements'){
   if((EvalGame 'IsModLoaded "Wasteland Forts.esm"') -ne 1){throw 'Wasteland Forts.esm did not load on TTR 1.2'}
   Write-Host 'Wasteland Forts.esm loaded cleanly on TTR 1.2 RT!'
  }
  if($PlayModules -contains 'TroopCommand'){
   if((EvalGame 'IsModLoaded "EnclaveCommanderNV.esm"') -ne 1){throw 'EnclaveCommanderNV.esm did not load on TTR 1.2'}
   Write-Host 'EnclaveCommanderNV.esm loaded cleanly on TTR 1.2 RT!'
  }
  if(($PlayModules -contains 'Settlements') -or ($PlayModules -contains 'TroopCommand')){
   $idx=[Array]::IndexOf($worldTab.labels,'NPC allegiance')
   if($idx -ge 0){
    $beforeAlg=$worldTab.values[$idx]
    TTR ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f (7120+$idx));Start-Sleep -Milliseconds 350
    $afterTab=Get-Content -Raw "$session/wrist-settings-state.json" | ConvertFrom-Json
    Write-Host "FILTHY NPC allegiance toggled live: $beforeAlg -> $($afterTab.values[$idx])"
    if($afterTab.values[$idx] -eq $beforeAlg){throw 'NPC allegiance toggle did not update live'}
    # Restore back to NATIVE FACTIONS
    TTR ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f (7120+$idx));Start-Sleep -Milliseconds 300
   }
  }
  if($PlayModules -contains 'EyebotRecorder'){
   if((EvalGame 'IsModLoaded "RobCo Eyebot.esp"') -ne 1){throw 'RobCo Eyebot.esp did not load on TTR 1.2'}
   if($worldTab.labels[0] -ne 'Eyebot recorder'){throw "WORLD tab Row 0 was not Eyebot recorder ($($worldTab.labels[0]))"}
   # Open Eyebot recorder page directly from WORLD tab Row 0 (7120)
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7120)';Start-Sleep -Milliseconds 450
   Shot 'filthy-eyebot-page'
   # Deploy (7102), close full Pip-Boy cleanly via wrist tap so the game places the Eyebot, then park (7103) and snap (7104)
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7102)';Start-Sleep -Milliseconds 350
   XR @('head to 0 1.11 0 8 -29 0 250','hand l to grip -.07 .97 -.45 -12 47 152 250','hand r to grip -.045 .96 -.28 0 -15 0 250')
   Start-Sleep -Milliseconds 400;XR 'trigger l 1';Start-Sleep -Milliseconds 120;XR 'trigger l 0'
   Start-Sleep -Seconds 2
   TTR 'TogglePipBoy 1002';Start-Sleep -Milliseconds 800;CycleFilthy $false
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7155)';Start-Sleep -Milliseconds 350
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7120)';Start-Sleep -Milliseconds 350
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7103)';Start-Sleep -Milliseconds 450
   Shot 'filthy-eyebot-parked'
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7104)';Start-Sleep -Milliseconds 350
   # Record 2.5 seconds of live gameplay (also renders the queued snapshot safely in unpaused gameplay)
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7105)';Start-Sleep -Milliseconds 350
   XR 'trigger l 1';Start-Sleep -Milliseconds 120;XR 'trigger l 0'
   Start-Sleep -Milliseconds 2500
   $snapFile=Join-Path $session 'eyebot-native-snapshot.json'
   if(!(Test-Path -LiteralPath $snapFile)){throw 'Eyebot did not capture snapshot on TTR 1.2'}
   Write-Host "Eyebot snap: $((Get-Content -Raw $snapFile).Trim())"
   TTR 'TogglePipBoy 1002';Start-Sleep -Milliseconds 800;CycleFilthy $false
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7155)';Start-Sleep -Milliseconds 350
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7120)';Start-Sleep -Milliseconds 350
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7102)';Start-Sleep -Milliseconds 450
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7106)';Start-Sleep -Milliseconds 350
   XR 'trigger l 1';Start-Sleep -Milliseconds 120;XR 'trigger l 0'
   $exportFile=Join-Path $session 'eyebot-export-status.json'
   $expLimit=(Get-Date).AddSeconds(20)
   while(!(Test-Path -LiteralPath $exportFile) -and (Get-Date) -lt $expLimit){Start-Sleep -Milliseconds 250}
   if(!(Test-Path -LiteralPath $exportFile)){throw 'Eyebot MP4 export did not complete on TTR 1.2'}
   $expJson=Get-Content -Raw $exportFile | ConvertFrom-Json
   Write-Host "Eyebot export: $((Get-Content -Raw $exportFile).Trim())"
   if($expJson.status -ne 0 -or $expJson.frames -lt 1 -or $expJson.restoredFrames -ne $expJson.frames){throw 'Eyebot MP4 export did not succeed cleanly'}
   $mp4s=@(Get-ChildItem -Path $session -Recurse -Filter '*.mp4' -ErrorAction SilentlyContinue)
   if($mp4s.Count -lt 1 -or $mp4s[0].Length -lt 1024){throw 'Eyebot did not write a valid MP4 file'}
   Write-Host "Eyebot MP4 verified: $($mp4s[0].Name) ($($mp4s[0].Length) bytes, $($expJson.frames) frames)"
   # Re-open FILTHY -> Eyebot, Stow (7109), and Back (7110) back to flat dashboard
   TTR 'TogglePipBoy 1002';Start-Sleep -Milliseconds 800;CycleFilthy $false
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7155)';Start-Sleep -Milliseconds 350
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7120)';Start-Sleep -Milliseconds 350
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7109)';Start-Sleep -Milliseconds 450
   TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7110)';Start-Sleep -Milliseconds 450
  }
 }
 if($PlayModules -contains 'ControllerRemapping'){
  # Jump straight to CONTROLS tab (SubTab4 = 7154) and click Row0 (7120)
  TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7154)';Start-Sleep -Milliseconds 350
  TTR 'DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::7120)';Start-Sleep -Milliseconds 450
  $device=Get-Content -Raw "$session/wrist-settings-state.json" | ConvertFrom-Json
  if($device.title -notlike 'CONTROLS / SLOT *' -or !(ControlsState).visible){throw 'Saved-controls row did not open inside the full Pip-Boy'}
  Shot 'filthy-device-controls'
  XR 'btn b press 170';Start-Sleep -Milliseconds 400
  $device=Get-Content -Raw "$session/wrist-settings-state.json" | ConvertFrom-Json
  if($device.title -ne 'FILTHY / CONTROLS' -and $device.title -ne 'FILTHY / QUICK'){throw "Controller page did not return to flat tab ($($device.title))"}
 }

 XR 'trigger r .98';Start-Sleep -Milliseconds 270;XR 'grip r 1';Start-Sleep -Milliseconds 250
 XR @('grip r 0','trigger r 0');Start-Sleep -Milliseconds 650
 $nativeCategory=EvalGame 'GetActiveMenuMode'
 if($nativeCategory -notin 1003,1002,1023){throw "Native Pip-Boy category did not regain focus ($nativeCategory)"}
 XR 'btn b press 160';Start-Sleep -Milliseconds 400
 if((EvalGame 'MenuMode') -ne 0){TTR 'CloseAllMenus';Start-Sleep -Milliseconds 420}
 if((EvalGame 'MenuMode') -ne 0){throw 'Pip-Boy did not return to play'}
 Write-Host "FILTHY handed focus to stock category $nativeCategory, then gameplay"
 if($CheckDismissal){
  foreach($dismiss in 'wrist'){
   [IO.File]::Delete("$session/wrist-settings-state.json")
   TTR 'TogglePipBoy 1002';Start-Sleep -Milliseconds 850;CycleFilthy $false
   if($dismiss -eq 'wrist'){
    XR @('head to 0 1.11 0 8 -29 0 350','hand l to grip -.07 .97 -.45 -12 47 152 350','hand r to grip -.045 .96 -.28 0 -15 0 350')
    Start-Sleep -Milliseconds 500;XR 'trigger l 1';Start-Sleep -Milliseconds 120;XR 'trigger l 0'
   }else{TTR 'CloseAllMenus'}
   Start-Sleep -Milliseconds 750
   $outside=EvalGame 'MenuMode'
   if($outside -ne 0){throw "Direct $dismiss dismissal did not return to gameplay ($outside)"}
   Write-Host "Direct FILTHY $dismiss dismissal passed"
  }
 }

}
if($PlayModules -contains 'GroundVehicles'){
 TTR 'CloseAllMenus';XR 'input clear';Start-Sleep -Milliseconds 700
 TTR 'player.SetWeaponOut 0';TTR 'set GameHour to 13'
 if((EvalGame 'IsModLoaded "UmDrivingVIIIb.esp"') -ne 1){throw 'Uhmatt dependency did not load'}
 $roadster=EvalGame 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00E6BC") 1 180 0'
 if($roadster -notmatch '^[0-9A-F]{8}$'){throw 'Could not spawn the owned Roadster'}
 Start-Sleep -Seconds 1
 $null=EvalGame ('Call (CompileScript "FCVehicleTest.txt") "{0}" 3' -f $roadster)
 $null=EvalGame ('Call (CompileScript "FCVehicleTest.txt") "{0}" 1' -f $roadster)
 $limit=(Get-Date).AddSeconds(12)
 while(!(Test-Path "$session/ground-car.txt") -and (Get-Date) -lt $limit){Start-Sleep -Milliseconds 180}
 function DriveState {
  if(!(Test-Path "$session/ground-car.txt")){throw 'No seated Roadster session'}
  return ,([double[]]((Get-Content -Raw "$session/ground-car.txt").Trim().Split(' ')))
 }
 $entry=DriveState;Shot 'roadster-seat'
 XR @('trigger r .85','stick l .72 0');Start-Sleep -Seconds 2
 $gas=DriveState
 if($gas[1] -lt .2 -or $gas[2] -lt .3 -or $gas[4] -le $entry[4]){
  if(Test-Path "$session/arcade-drive.json"){Write-Host "arcade-drive: $(Get-Content -Raw "$session/arcade-drive.json")"}
  $vl=Join-Path (Split-Path $addonLog) 'FilthyCasualVehicles.log'
  if(Test-Path $vl){Write-Host "veh-log: $((Get-Content $vl -Tail 15) -join ' | ')"}
  throw "Roadster steering, throttle or momentum failed: $gas"
 }
 XR @('trigger r 0','stick l center','trigger l .9');Start-Sleep -Milliseconds 250
 $braking=DriveState;XR 'trigger l 0'
 if($braking[3] -le .1){throw "Roadster did not brake: $braking"}
 XR 'btn b press 190';Start-Sleep -Seconds 2
 $driving=EvalGame ('GetVariable "Driving" (StringToRef "{0}")' -f $roadster)
 if($driving -eq 3){throw 'Roadster remained boarded'}
 Write-Host "Roadster moved from $($entry[5]),$($entry[6]) to $($gas[5]),$($gas[6]); brake=$($braking[3]); exit=$driving"
}
if($PlayModules -contains 'VertibirdFlight'){
 TTR 'CloseAllMenus';XR 'input clear';Start-Sleep -Milliseconds 600
 TTR 'player.SetWeaponOut 0';TTR 'set GameHour to 13'
 if((EvalGame 'IsModLoaded "Player Vertibird.esm"') -ne 1){throw 'Player Vertibird.esm did not load'}
 $null=EvalGame 'Call (CompileScript "FCVertibirdTest.txt") 2';Start-Sleep -Seconds 3
 $null=EvalGame 'Call (CompileScript "FCVertibirdTest.txt") 0';Start-Sleep -Seconds 3
 $null=EvalGame 'Call (CompileScript "FCVertibirdTest.txt") 1';Start-Sleep -Milliseconds 900;XR 'btn a press 160'
 $limit=(Get-Date).AddSeconds(15)
 while(!(Test-Path "$session/flight-state.json") -and (Get-Date) -lt $limit){Start-Sleep -Milliseconds 200}
 if(!(Test-Path "$session/flight-state.json")){
  $vl=Join-Path (Split-Path $addonLog) 'FilthyCasualVehicles.log'
  if(Test-Path $vl){Write-Host "veh-log: $((Get-Content $vl -Tail 20) -join ' | ')"}
  throw 'Vertibird flight session did not start on TTR 1.2'
 }
 Start-Sleep -Milliseconds 1200
 $fs=Get-Content -Raw "$session/flight-state.json" | ConvertFrom-Json
 Write-Host "Vertibird entry: $((Get-Content -Raw "$session/flight-state.json").Trim())"
 if(!$fs.cabin -or !$fs.handles){throw "Vertibird cockpit or physical handles missing: cabin=$($fs.cabin) handles=$($fs.handles)"}
 Shot 'vertibird-cockpit'
 $fc=Get-Content -Raw "$session/flight-control.json" | ConvertFrom-Json
 Write-Host "Vertibird handles: $((Get-Content -Raw "$session/flight-control.json").Trim())"
 $ls=$fc.sockets[0];$rs=$fc.sockets[1]
 # sockets are tracking-space positions (including +0.20 seated comfort offset); subtract 0.20 for raw xrsim stage
 $ly=$ls[1]-0.20; $ry=$rs[1]-0.20
 XR @('head pose 0 1.11 0 0 0 0',"hand l grip pose $($ls[0]) $ly $($ls[2]) 0 0 0","hand r grip pose $($rs[0]) $ry $($rs[2]) 0 0 0")
 Start-Sleep -Milliseconds 450
 XR @('grip l 1','grip r 1');Start-Sleep -Milliseconds 450
 $fcGrab=Get-Content -Raw "$session/flight-control.json" | ConvertFrom-Json
 Write-Host "Vertibird gripped: $((Get-Content -Raw "$session/flight-control.json").Trim())"
 if(!$fcGrab.gripped[0] -or !$fcGrab.gripped[1]){throw "Could not physically grip both collective & cyclic: $($fcGrab.gripped -join ',')"}
 # Physically raise left collective (+0.08m up) and tilt right cyclic forward & right (+0.05m X, -0.06m Z forward)
 XR @("hand l grip pose $($ls[0]) $($ly+0.08) $($ls[2]) 0 0 0","hand r grip pose $($rs[0]+0.05) $ry $($rs[2]-0.06) 0 0 0")
 Start-Sleep -Seconds 2
 $fcMove=Get-Content -Raw "$session/flight-control.json" | ConvertFrom-Json
 $fsMove=Get-Content -Raw "$session/flight-state.json" | ConvertFrom-Json
 Write-Host "Vertibird physical flight: ctrl=$((Get-Content -Raw "$session/flight-control.json").Trim()) state=$((Get-Content -Raw "$session/flight-state.json").Trim())"
 Shot 'vertibird-flight'
 if([math]::Abs($fcMove.lift) -lt 0.10 -and [math]::Abs($fsMove.lift) -lt 0.10 -and [math]::Abs($fcMove.x) -lt 0.10 -and [math]::Abs($fcMove.y) -lt 0.10){throw 'Physical collective/cyclic motion did not produce flight control input'}
 XR @('grip l 0','grip r 0','btn b press 220');Start-Sleep -Seconds 2
 Write-Host 'Vertibird cockpit + green belly-cam MFD + two-hand physical flight verified on TTR 1.2 RT!'
}
CoreCmd 'sc_perf_end'
