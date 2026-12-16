param([switch]$InstalledPreset,[switch]$CheckDismissal,[switch]$OnlyPlayModules,[switch]$ReloadControls,[switch]$GameplayOff,[switch]$Raster,[switch]$Baseline,[switch]$ReviewEyes,[ValidateSet("WeaponWheel","ConsumableWheel","MouthConsumption","HolsterLayer","ReloadMode","WeaponTutorial","ControlsBook","WorldPanels","FingerGestures","ControllerRemapping","FilthyMenu","EyebotRecorder","GroundVehicles","VertibirdFlight","Settlements","TroopCommand")][string[]]$PlayModules)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$mo='D:\TTWVR\Filthy Flashlight'
$profile=Join-Path $mo 'profiles\TTWVR - Addon QA'
$qaMod=Join-Path $mo 'mods\Filthy Field QA'
$session=Join-Path $repo 'work\field-simulator'
$output=Join-Path $repo 'work\field-review'
if(!$ReviewEyes){$output=Join-Path $session 'review'}
$native=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$inbox=Join-Path $native 'NVVR-cmd.txt'
$addonLog='D:\SteamLibrary\steamapps\common\Fallout New Vegas\SeatedControls.log'
$gameExe=Join-Path (Split-Path $addonLog) 'FalloutNV.exe'
$Tag=if($Raster){'raster'}else{'rt'}
if($Baseline){$Tag='baseline'}
$zip=Join-Path $repo 'outputs\Filthy-Casuals-TTR-1.2-Modular-Preview.zip'
if($PlayModules -or $GameplayOff){$zip=Join-Path $repo 'outputs\Filthy-Casuals-TTR-1.2-Gameplay-QA.zip'}
if(Get-Process FalloutNV,ModOrganizer -ErrorAction SilentlyContinue){throw 'Play session is open'}
foreach($slot in $profile,$qaMod,$session,$inbox){if(Test-Path -LiteralPath $slot){throw "Occupied: $slot"}}
$carMod=Join-Path $mo 'mods\Filthy QA Uhmatt'
$carSource='D:\TTW\Retired VR data\Previous profiles and mods\mods\Uhmatt Drivable Cars 8b'
$carLink=$false
$birdMod=Join-Path $mo 'mods\Filthy QA Vertibird'
$birdSource='D:\TTW\Retired VR data\Previous profiles and mods\mods\Vertibird Player Home 4.18'
$birdLink=$false
$pilotMod=Join-Path $mo 'mods\Filthy QA PilotInside'
$pilotSource='D:\TTW\Retired VR data\Previous profiles and mods\mods\Vertibird Player Home - Pilot Inside'
$pilotLink=$false
$fortMod=Join-Path $mo 'mods\Filthy QA Forts'
$fortSource='D:\TTW\Retired VR data\Previous profiles and mods\mods\Wasteland Forts'
$fortLink=$false
$enclaveMod=Join-Path $mo 'mods\Filthy QA Enclave'
$enclaveSource='D:\TTW\Retired VR data\Previous profiles and mods\mods\Enclave Commander - Optional Original'
$enclaveLink=$false
$saved=@{}
foreach($file in @((Join-Path $mo 'ModOrganizer.ini'),(Join-Path $native 'TTWVR.state'),(Join-Path $native 'TTWVR.log'),(Join-Path $native 'TTWVR-prev.log'),(Join-Path (Split-Path $addonLog) 'FilthyCasualVehicles.log'),$addonLog)){
 $saved[$file]=if(Test-Path -LiteralPath $file){[IO.File]::ReadAllBytes($file)}
}
function XR([string[]]$lines){& "$repo\xrsim\xrsim-cmd.ps1" -Dir $session -Lines $lines -Quiet | Out-Null}
function TTR([string]$line){
 if($game.HasExited){throw 'QA game exited'}
 $tmp="$inbox.field-qa"
 [IO.File]::WriteAllText($tmp,"console $line");[IO.File]::Move($tmp,$inbox)
 $until=[datetime]::UtcNow.AddSeconds(7)
 while(Test-Path -LiteralPath $inbox){if([datetime]::UtcNow -gt $until){throw "Unconsumed command $line"};Start-Sleep -Milliseconds 100}
}
function Probe([string]$name){
 $path=Join-Path $session 'field-state.txt';[IO.File]::Delete($path)
 [IO.File]::WriteAllText((Join-Path $session 'field-probe'),'probe')
 $until=(Get-Date).AddSeconds(4)
 while(!(Test-Path -LiteralPath $path)){if((Get-Date) -gt $until){throw "Missing field diagnostics for $name"};Start-Sleep -Milliseconds 60}
 $v=[IO.File]::ReadAllText($path);Write-Host "$name : $v";return @($v.Split(' ')|ForEach-Object {[double]::Parse($_,[cultureinfo]::InvariantCulture)})
}
function Shot([string]$name){
 $s=& "$repo\xrsim\xrsim-shot.ps1" -Dir $session -Tag $name -Quiet
 if($s.ProjViews -ne 2 -or $s.NonBlackPctL -lt 1 -or $s.NonBlackPctR -lt 1){throw 'Missing stereo world'}
 Copy-Item -LiteralPath $s.Sbs -Destination (Join-Path $output "$Tag-$name.png")
 Write-Host "$Tag $name frame $($s.Frame)"
}
$game=$null;$started=Get-Date
try{
 foreach($d in $session,$profile,$qaMod,$output){[void][IO.Directory]::CreateDirectory($d)}
 if($ReloadControls){
  if($PlayModules -notcontains 'ControllerRemapping'){throw 'Reload check requires saved controls'}
  [void][IO.Directory]::CreateDirectory("$session/controls-profiles")
  Copy-Item -LiteralPath "$repo/work/field-review/test-controls.fcp" -Destination "$session/controls-profiles/profile-1.fcp"
 }
 Get-ChildItem -LiteralPath (Join-Path $mo 'profiles\TTWVR 1.2 - Filthy Flashlight') -File | Copy-Item -Destination $profile
 $save=[IO.Directory]::CreateDirectory((Join-Path $profile 'saves'))
 foreach($ext in 'fos','nvse'){Copy-Item -LiteralPath "D:\TTW\Retired VR data\Previous profiles and mods\profiles\TTWVR - Addon QA\saves\SC_QA_fixture.$ext" -Destination $save.FullName}
 Add-Type -AssemblyName System.IO.Compression.FileSystem
 $arc=[IO.Compression.ZipFile]::OpenRead($zip)
 try {
  foreach($entry in $arc.Entries){
   if($InstalledPreset){continue}
   if($entry.FullName -notmatch '^([^/]+)/(.+)$'){continue}
   $folder=$Matches[1];$relative=$Matches[2]
   $wantVehicleRt=($PlayModules -contains 'GroundVehicles') -or ($PlayModules -contains 'VertibirdFlight')
   if($folder -notin 'Flashlight','Grip','Height','Walking','FieldRuntime','Recipes','Bottles','Reference','Readme' -and
      !($PlayModules -and ($folder -in 'GameCore','GameInput' -or ($wantVehicleRt -and $folder -eq 'VehicleRuntime') -or $folder -in $PlayModules))){continue}
   if($OnlyPlayModules -and $folder -notin $PlayModules -and $folder -notin 'Readme','GameCore','GameInput' -and !($wantVehicleRt -and $folder -eq 'VehicleRuntime')){continue}
   if($GameplayOff -and $folder -ne 'Readme'){continue}
   if($Baseline -and $folder -in 'Grip','Height','Walking','Bottles','Recipes'){continue}
   $dest=[IO.Path]::GetFullPath((Join-Path $qaMod $relative))
   if(!$dest.StartsWith($qaMod+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid package path'}
   [void][IO.Directory]::CreateDirectory((Split-Path $dest))
   [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$dest,$false)
  }
 }finally{$arc.Dispose()}
 if(!$InstalledPreset){
  foreach($file in 'plugins.txt','loadorder.txt'){
   $path=Join-Path $profile $file
   [IO.File]::WriteAllLines($path,@([IO.File]::ReadAllLines($path)|Where-Object {$_ -ne 'UmDrivingVIIIb.esp' -and $_ -ne 'Filthy Casual Controls Book.esp' -and $_ -ne 'RobCo Eyebot.esp' -and $_ -ne 'Player Vertibird.esm' -and $_ -ne 'Vertibird Player Home - pilot inside.esp' -and $_ -ne 'Wasteland Forts.esm' -and $_ -ne 'EnclaveCommanderNV.esm'}))
  }
 }
 if($PlayModules -contains 'ControlsBook' -and !$InstalledPreset){
  foreach($file in 'plugins.txt','loadorder.txt'){
   [IO.File]::AppendAllText((Join-Path $profile $file),"`r`nFilthy Casual Controls Book.esp`r`n")
  }
 }
 if($PlayModules -contains 'EyebotRecorder' -and !$InstalledPreset){
  foreach($file in 'plugins.txt','loadorder.txt'){
   [IO.File]::AppendAllText((Join-Path $profile $file),"`r`nRobCo Eyebot.esp`r`n")
  }
 }
 if($PlayModules -contains 'GroundVehicles'){
  if(!$InstalledPreset){
   if(Test-Path -LiteralPath $carMod){throw 'Vehicle QA slot is occupied'}
   if(!(Test-Path -LiteralPath "$carSource/UmDrivingVIIIb.esp")){throw 'Vehicle dependency missing'}
   New-Item -ItemType Junction -Path $carMod -Target $carSource | Out-Null;$carLink=$true
   foreach($file in 'plugins.txt','loadorder.txt'){
    [IO.File]::AppendAllText((Join-Path $profile $file),"`r`nUmDrivingVIIIb.esp`r`n")
   }
  }
  $udf=Join-Path $qaMod 'NVSE/user_defined_functions'
  [void][IO.Directory]::CreateDirectory($udf)
  Copy-Item -LiteralPath "$PSScriptRoot/fixtures/FCVehicleTest.txt" -Destination $udf
 }
 if($PlayModules -contains 'VertibirdFlight'){
  if(!$InstalledPreset){
   foreach($pair in @(@($birdMod,$birdSource,'Player Vertibird.esm'),@($pilotMod,$pilotSource,'Vertibird Player Home - pilot inside.esp'))){
    if(Test-Path -LiteralPath $pair[0]){throw "Vertibird QA slot is occupied: $($pair[0])"}
    if(!(Test-Path -LiteralPath "$($pair[1])\$($pair[2])")){throw "Vertibird dependency missing: $($pair[2])"}
    New-Item -ItemType Junction -Path $pair[0] -Target $pair[1] | Out-Null
   }
   $birdLink=$true;$pilotLink=$true
   foreach($file in 'plugins.txt','loadorder.txt'){
    [IO.File]::AppendAllText((Join-Path $profile $file),"`r`nPlayer Vertibird.esm`r`nVertibird Player Home - pilot inside.esp`r`n")
   }
  }
  $udf=Join-Path $qaMod 'NVSE/user_defined_functions'
  [void][IO.Directory]::CreateDirectory($udf)
  Copy-Item -LiteralPath 'D:\TTW\Retired VR data\Previous profiles and mods\mods\TTWVR - Vertibird Development\NVSE\user_defined_functions\FCVertibirdTest.txt' -Destination $udf
 }
 if($PlayModules -contains 'Settlements' -and !$InstalledPreset -and (Test-Path -LiteralPath "$fortSource\Wasteland Forts.esm")){
  if(Test-Path -LiteralPath $fortMod){throw "Forts QA slot occupied"}
  New-Item -ItemType Junction -Path $fortMod -Target $fortSource | Out-Null;$fortLink=$true
  foreach($file in 'plugins.txt','loadorder.txt'){[IO.File]::AppendAllText((Join-Path $profile $file),"`r`nWasteland Forts.esm`r`n")}
 }
 if($PlayModules -contains 'TroopCommand' -and !$InstalledPreset -and (Test-Path -LiteralPath "$enclaveSource\EnclaveCommanderNV.esm")){
  if(Test-Path -LiteralPath $enclaveMod){throw "Enclave QA slot occupied"}
  New-Item -ItemType Junction -Path $enclaveMod -Target $enclaveSource | Out-Null;$enclaveLink=$true
  foreach($file in 'plugins.txt','loadorder.txt'){[IO.File]::AppendAllText((Join-Path $profile $file),"`r`nEnclaveCommanderNV.esm`r`n")}
 }
 if($Raster){
  $ini='NVSE\Plugins\TTWVR\TTWVR.ini'
  $dest=Join-Path $qaMod $ini;[void][IO.Directory]::CreateDirectory((Split-Path $dest))
  $cfg=[IO.File]::ReadAllText((Join-Path "$mo\mods\TTWVR 1.2" $ini)) -replace '(?m)^Ray Tracing=On','Ray Tracing=Off'
  [IO.File]::WriteAllText($dest,$cfg)
 }
 $list=Join-Path $profile 'modlist.txt'
 $old=[IO.File]::ReadAllText($list)
 if(!$InstalledPreset){
  $old=$old -replace '(?m)^\+(Filthy[^\r\n]*)','-$1' -replace '(?m)^\+Uhmatt Drivable Cars 8b[\r]?$','-Uhmatt Drivable Cars 8b'
 }
 if($carLink){$old="+Filthy QA Uhmatt`r`n"+$old}
 if($pilotLink){$old="+Filthy QA PilotInside`r`n"+$old}
 if($birdLink){$old="+Filthy QA Vertibird`r`n"+$old}
 if($fortLink){$old="+Filthy QA Forts`r`n"+$old}
 if($enclaveLink){$old="+Filthy QA Enclave`r`n"+$old}
 [IO.File]::WriteAllText($list,"+Filthy Field QA`r`n"+$old)
 if($OnlyPlayModules -or $GameplayOff){foreach($f in 'plugins.txt','loadorder.txt'){$path=Join-Path $profile $f;[IO.File]::WriteAllLines($path,@([IO.File]::ReadAllLines($path)|Where-Object {$_ -ne 'Filthy Saloon Supplies.esp'}))}}
 if(!$OnlyPlayModules -and !$Baseline -and !$GameplayOff){foreach($name in 'plugins.txt','loadorder.txt'){$path=Join-Path $profile $name;if([IO.File]::ReadAllLines($path) -notcontains 'Filthy Saloon Supplies.esp'){[IO.File]::AppendAllText($path,"`r`nFilthy Saloon Supplies.esp`r`n")}}}
 $launch=Join-Path $session 'launch.cmd'
 @("@echo off","set XR_RUNTIME_JSON=$repo\xrsim\runtime.json","set BVR_XRSIM_DIR=$session","set SEATED_TEST_DIR=$session","set SC_TEST_PRESENTATION=1","set SC_TEST_ISOLATE_BODY=1","set XR_API_LAYER_PATH=","set XR_ENABLE_API_LAYERS=",'set "PATH=C:\Program Files (x86)\Steam;%PATH%"',('cd /d "'+$mo+'"'),'"ModOrganizer.exe" -p "TTWVR - Addon QA" "Tale of Two Wastelands"') | Set-Content -LiteralPath $launch -Encoding ASCII
 Start-Process explorer.exe -ArgumentList ('"'+$launch+'"') -WindowStyle Hidden
 $until=(Get-Date).AddSeconds(75)
 do{Start-Sleep -Milliseconds 300
  $game=Get-Process FalloutNV -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq $gameExe -and $_.StartTime -ge $started} | Select-Object -First 1
  try{$s=Get-Content -Raw "$session\state.json" -ErrorAction Stop | ConvertFrom-Json}catch{$s=$null}
 }until(($game -and $s.sessionRunning -and $s.pid -eq $game.Id) -or (Get-Date) -gt $until)
 if(!$s.sessionRunning -or !$game -or $s.pid -ne $game.Id){throw 'Isolated XR session did not start'}
 XR @('spectator off','capture off','capture layers off','input clear','head pose 0 1.11 0 0 0 0')
 Start-Sleep -Seconds 3
 XR 'btn a press 150';TTR 'load SC_QA_fixture';Start-Sleep -Seconds 8
 XR 'btn a press 150';TTR 'cow WastelandNV -16 -3';Start-Sleep -Seconds 5
 TTR 'player.SetPosEx -64200 -11660 7320';TTR 'player.SetAngle Z 285';TTR 'set GameHour to 22';TTR 'TogglePipBoyLight 1'
 if($GameplayOff){
  $names=@((Get-Process -Id $game.Id).Modules | ForEach-Object ModuleName)
  foreach($name in 'SeatedControls.dll','SeatedInput.dll','FilthyCasualNativeSettings.dll','FilthyCasualVehicles.dll','FilthyFieldComfort.dll'){
   if($name -in $names){throw "Unselected module loaded: $name"}
  }
  if('TTWVR.dll' -notin $names){throw 'Native TTR module missing'}
  TTR 'TogglePipBoy 1002';Start-Sleep -Milliseconds 600;Shot 'all-off-stock-pipboy'
  if($CheckDismissal){
   XR 'trigger r .98';Start-Sleep -Milliseconds 300;XR 'grip r 1';Start-Sleep -Milliseconds 250;XR @('grip r 0','trigger r 0');Start-Sleep -Milliseconds 950
   Shot 'stock-data'
  }
  TTR 'CloseAllMenus';Start-Sleep -Milliseconds 750
  TTR 'player.SetWeaponOut 0';Shot 'stock-dismissed'
  Write-Host 'Stock Pip-Boy closed and gameplay continued with all options off'
  return
 }
 if($PlayModules){
  . "$PSScriptRoot/ttr120-play-actions.ps1"
  if(!$OnlyPlayModules){
   $pattern=if($Raster){'RT requested=0'}else{'RT requested=1 composite recent=1'}
   if(!(Select-String -LiteralPath $addonLog -SimpleMatch $pattern -Quiet)){throw "Renderer evidence missing: $pattern"}
   Write-Host "Installed flashlight: $pattern"
  }
  return
 }
 XR @('head pose 0 .95 0 0 -22 0','hand l grip pose -.15 .96 -.44 -25 42 -12','hand r grip pose .45 .52 .05 0 0 0')
 Start-Sleep -Seconds 2;Shot 'lamp-on';TTR 'TogglePipBoyLight 0';Start-Sleep -Milliseconds 600;Shot 'lamp-off'
 XR @('grip l 0','grip r 0','stick l center');Start-Sleep -Milliseconds 450
 XR @('grip l .60','stick l 0 .40');Start-Sleep -Milliseconds 500
 XR @('grip l .35','stick l 0 .75');Start-Sleep -Milliseconds 350
 XR @('grip l .18','stick l center');Start-Sleep -Milliseconds 450
 TTR 'player.AddItem 0001519E 2';Start-Sleep -Milliseconds 450
 $pre=Probe 'before drinking';TTR 'player.EquipItem 0001519E';Start-Sleep -Milliseconds 650
 $one=Probe 'one drink';TTR 'player.EquipItem 0001519E';Start-Sleep -Milliseconds 650
 $two=Probe 'two drinks'
 XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650');Start-Sleep -Milliseconds 800
 function Tap {XR 'trigger l 1';Start-Sleep -Milliseconds 80;XR 'trigger l 0';Start-Sleep -Milliseconds 550}
 Tap;Shot 'pip-boy';$opened=Probe 'pip-boy open'
 Tap;Shot 'return';$closed=Probe 'pip-boy closed'
 if($Baseline){
  if($two[0] -ne $pre[0] -or $two[6] -ne $pre[6]-2 -or $opened[5] -ne 1 -or $closed[5] -ne 0){throw 'Stock consumption or wrist control differed'}
  Write-Host 'Stock consumption and wrist comparison passed';return
 }
 TTR 'player.SetAV Repair 80';TTR 'player.ShowRecipeMenu 0013B2C1';Start-Sleep -Seconds 1
 TTR 'ClickMenuButton "TutorialMenu#3" 1';Start-Sleep -Milliseconds 300
 $bench=Probe 'workbench';Shot 'workbench'
 if($one[0] -ne $pre[0]+1 -or $two[0] -ne $pre[0]+2 -or $two[6] -ne $pre[6]-2){throw 'Empty bottles did not follow both consumptions'}
 # Cycle through the native workbench categories. Read the selected recipe
 # before confirming so QA never crafts an unrelated inventory item.
 $target=$bench[2];$selected=$bench
 for($category=0;$category -lt 14 -and $selected[4] -ne $target;++$category){
  TTR 'ClickMenuButton "RecipeMenu#2" 1'
  $selected=Probe "workbench category $category"

 }
 if($selected[4] -eq $target){
  Shot 'drinking-glass';TTR 'ClickMenuButton "RecipeMenu#7" 1';Start-Sleep -Milliseconds 450
  TTR 'ClickMenuButton "QuantityMenu#4" 1';Start-Sleep -Milliseconds 500
  $made=Probe 'crafted'
  if($made[0] -ne $two[0]-2 -or $made[1] -ne $two[1]+1){throw 'Workbench inventory transaction did not complete'}
 }else{throw 'Drinking glass recipe was not selected'}
 $activity=[IO.File]::ReadAllText((Join-Path $session 'comfort.log'))
 foreach($pattern in 'XR ready height=0.200000 grip=1 walking=1','grip 0.600000 -> 1.000000','grip 0.180000 -> 0.000000','walk 0.400000 -> 0.293056','walk 0.750000 -> 0.910811'){
  if(!$activity.Contains($pattern)){throw "Missing runtime input result $pattern"}
 }
 if(!(Select-String -LiteralPath $addonLog -Pattern 'tracking offset=0.200 rawEye=1.110 eye=1.310' -Quiet)){throw 'Adjusted tracked height was not measured'}
 if($opened[5] -eq 0 -or $closed[5] -ne 0){throw 'Native wrist tap did not cycle the Pip-Boy'}
 if($bench[2] -le 0 -or $bench[3] -le 0){throw 'Workshop recipe or category missing'}
 $coreLogText=[IO.File]::ReadAllText($addonLog)
 if($PlayModules -contains 'HolsterLayer' -and !$coreLogText.Contains('TTR 1.2 holster layer ready')){throw 'HolsterLayer did not initialize on TTR 1.2'}
 if($PlayModules -contains 'WorldPanels' -and !$coreLogText.Contains('TTR 1.2 installed dialogue placement and stable world HUDs')){throw 'WorldPanels presentation adapter did not install on TTR 1.2'}
 if($PlayModules -contains 'ReloadMode' -and !$coreLogText.Contains('RELOAD preference applied:')){throw 'ReloadMode did not apply native bManual preference on TTR 1.2'}
 if($PlayModules -contains 'ControlsBook' -and $coreLogText -notmatch 'BOOK form=[0-9A-F]+ ready=1'){throw 'ControlsBook did not initialize on TTR 1.2'}
 if($PlayModules -contains 'GroundVehicles'){
  $vehLog=Join-Path (Split-Path $addonLog) 'FilthyCasualVehicles.log'
  if(!(Test-Path -LiteralPath $vehLog) -or ([IO.File]::ReadAllText($vehLog) -notmatch 'Indexed \d+ installed Uhmatt vehicle bases')){throw 'GroundVehicles did not index all Uhmatt vehicle bases on TTR 1.2'}
 }
 Write-Host 'All new TTR 1.2 modules verified in simulator log!'
}finally{
 if($ReviewEyes -and (Test-Path "$session\comfort.log")){Copy-Item -LiteralPath "$session\comfort.log" -Destination "$output\$Tag-comfort.log" -Force}
 if($ReviewEyes -and $PlayModules -and (Test-Path -LiteralPath $addonLog)){Get-Content -LiteralPath $addonLog -Tail 160 | Set-Content "$output\core.log"}
 if($ReviewEyes -and (Test-Path -LiteralPath $addonLog)){Select-String -LiteralPath $addonLog -Pattern 'tracking offset=|composite recent=|WRIST RIG' | Select-Object -Last 12 | ForEach-Object {$_.Line} | Set-Content "$output\$Tag-lamp.log"}
 if($game -and !$game.HasExited){try{TTR 'qqq'}catch{};if(!$game.WaitForExit(6000)){$game.Kill();[void]$game.WaitForExit(5000)}}
 foreach($perfName in 'core-perf.json','eyebot-perf.json','vehicle-perf.json'){
  $pf=Join-Path $session $perfName
  if(Test-Path -LiteralPath $pf){Write-Host "PERF $perfName : $((Get-Content -Raw $pf).Trim())"}
 }
 foreach($proc in @(Get-Process ModOrganizer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$mo\ModOrganizer.exe" -and $_.StartTime -ge $started})){if(!$proc.WaitForExit(6000)){$null=$proc.CloseMainWindow();if(!$proc.WaitForExit(4000)){throw 'QA organizer still open'}}}
 foreach($file in $saved.Keys){if($null -ne $saved[$file]){[IO.File]::WriteAllBytes($file,$saved[$file])}else{[IO.File]::Delete($file)}}
 if($carLink){
  $junction=Get-Item -LiteralPath $carMod
  if($junction.LinkType -ne 'Junction' -or $junction.Target -ne $carSource){throw 'Unexpected QA vehicle link'}
  [IO.Directory]::Delete($carMod,$false)
 }
 if($birdLink){[IO.Directory]::Delete($birdMod,$false)}
 if($pilotLink){[IO.Directory]::Delete($pilotMod,$false)}
 if($fortLink){[IO.Directory]::Delete($fortMod,$false)}
 if($enclaveLink){[IO.Directory]::Delete($enclaveMod,$false)}
 foreach($d in $profile,$qaMod,$session){if(Test-Path -LiteralPath $d){if((Resolve-Path -LiteralPath $d).Path -ne $d){throw 'Unexpected cleanup path'};Remove-Item -LiteralPath $d -Recurse -Force}}
 [IO.File]::Delete($inbox);[IO.File]::Delete("$inbox.field-qa")
}
