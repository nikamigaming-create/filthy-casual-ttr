param([switch]$InstalledPreset,[switch]$CheckDismissal,[switch]$OnlyPlayModules,[switch]$ReloadControls,[switch]$GameplayOff,[switch]$Raster,[switch]$Baseline,[switch]$ReviewEyes,[ValidateSet("WeaponWheel","ConsumableWheel","FingerGestures","ControllerRemapping","FilthyMenu","GroundVehicles")][string[]]$PlayModules)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$mo='D:\TTWVR\Filthy Flashlight'
$profile=Join-Path $mo 'profiles\TTWVR - Addon QA'
$qaMod=Join-Path $mo 'mods\Filthy Field QA'
$session=Join-Path $repo 'work\field-simulator'
$output=Join-Path $repo 'work\lamp-fix-review'

$native=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV'
$inbox=Join-Path $native 'NVVR-cmd.txt'
$addonLog='D:\SteamLibrary\steamapps\common\Fallout New Vegas\SeatedControls.log'
$gameExe=Join-Path (Split-Path $addonLog) 'FalloutNV.exe'
$Tag=if($Raster){'raster'}else{'rt'};if($env:FC_DLL){$Tag+='-old'}
if($Baseline){$Tag='baseline'}
$zip=Join-Path $repo 'outputs\Filthy-Casuals-TTR-1.2-Modular-Preview.zip'
if($PlayModules -or $GameplayOff){$zip=Join-Path $repo 'outputs\Filthy-Casuals-TTR-1.2-Gameplay-QA.zip'}
if(Get-Process FalloutNV,ModOrganizer -ErrorAction SilentlyContinue){throw 'Play session is open'}
foreach($slot in $profile,$qaMod,$session,$inbox){if(Test-Path -LiteralPath $slot){throw "Occupied: $slot"}}
$carMod=Join-Path $mo 'mods\Filthy QA Uhmatt'
$carSource='D:\TTW\Retired VR data\Previous profiles and mods\mods\Uhmatt Drivable Cars 8b'
$carLink=$false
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
   if($folder -notin 'Flashlight','GameCore','GameInput','Readme' -and
      !($PlayModules -and ($folder -in 'GameCore','GameInput' -or $folder -in $PlayModules))){continue}
   if($OnlyPlayModules -and $folder -notin $PlayModules -and $folder -notin 'Readme','GameCore','GameInput'){continue}
   if($GameplayOff -and $folder -ne 'Readme'){continue}
   if($Baseline -and $folder -in 'Grip','Height','Walking','Bottles','Recipes'){continue}
   $dest=[IO.Path]::GetFullPath((Join-Path $qaMod $relative))
   if(!$dest.StartsWith($qaMod+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'Invalid package path'}
   [void][IO.Directory]::CreateDirectory((Split-Path $dest))
   [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$dest,$false)
  }
 }finally{$arc.Dispose()}
 Copy-Item -LiteralPath $(if($env:FC_DLL){$env:FC_DLL}else{Join-Path $repo 'build\SeatedControls.dll'}) -Destination (Join-Path $qaMod 'NVSE\Plugins\SeatedControls.dll') -Force
 if(!$InstalledPreset){
  foreach($file in 'plugins.txt','loadorder.txt'){
   $path=Join-Path $profile $file
   [IO.File]::WriteAllLines($path,@([IO.File]::ReadAllLines($path)|Where-Object {$_ -ne 'UmDrivingVIIIb.esp'}))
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
 if($Raster){
  $ini='NVSE\Plugins\TTWVR\TTWVR.ini'
  $dest=Join-Path $qaMod $ini;[void][IO.Directory]::CreateDirectory((Split-Path $dest))
  $cfg=[IO.File]::ReadAllText((Join-Path "$mo\mods\TTWVR 1.2" $ini)) -replace '(?m)^Ray Tracing=On','Ray Tracing=Off'
  [IO.File]::WriteAllText($dest,$cfg)
 }
 $list=Join-Path $profile 'modlist.txt'
 $old=[IO.File]::ReadAllText($list)
 if(!$InstalledPreset){
  $old=$old -replace '(?m)^\+Filthy Flashlight[\r]?$','-Filthy Flashlight' -replace '(?m)^\+Uhmatt Drivable Cars 8b[\r]?$','-Uhmatt Drivable Cars 8b'
 }
 if($carLink){$old="+Filthy QA Uhmatt`r`n"+$old}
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
  $stop=Join-Path $output "$Tag-sweep.stop";$mp4=Join-Path $output "$Tag-sweep.mp4"
  foreach($p in $stop,$mp4,"$mp4".Replace('.mp4','.json'),"$mp4".Replace('.mp4','.ready.json')){if(Test-Path -LiteralPath $p){Remove-Item -LiteralPath $p}}
  XR @('head pose 0 1.11 0 0 -10 0','hand r grip pose .45 .52 .05 0 0 0','hand l grip pose -.15 .96 -.44 -25 42 -12')
  Start-Sleep -Seconds 2;Shot 'still-lamp'
  XR @('head to 0 1.11 0 0 -50 0 600','hand l grip pose -.15 .96 -.44 -10 -35 -12');Start-Sleep -Seconds 2;Shot 'still-rock'
  XR @('head pose 0 1.11 0 0 -10 0','hand l grip pose -.15 .96 -.44 -25 42 -12');Start-Sleep -Seconds 1
  XR @('spectator off','video on')
  $rec=Start-Process python.exe -WindowStyle Hidden -PassThru -ArgumentList @('-B',('"{0}\record-eyes.py"' -f $PSScriptRoot),'--pid',$game.Id,'--eye','right','--fps','24','--seconds','45','--encoder','libx264','--out',('"{0}"' -f $mp4),'--stop-file',('"{0}"' -f $stop)) -RedirectStandardError (Join-Path $output "$Tag-recorder.log")
  $until=(Get-Date).AddSeconds(12);while(!(Test-Path -LiteralPath ($mp4.Replace('.mp4','.ready.json')))){if($rec.HasExited -or (Get-Date) -gt $until){throw 'Final-eye capture failed to start'};Start-Sleep -Milliseconds 200}
  # Walk forward while the wrist sweeps: the housing and cone must stay on the hand.
  XR 'stick l 0 .75'
  foreach($pose in 'hand l to grip -.15 .96 -.44 -25 42 -12 500','hand l to grip -.30 1.05 -.40 -10 10 -12 500','hand l to grip -.05 .80 -.50 -40 80 -12 500','hand l to grip -.15 .96 -.44 -25 42 -12 500'){XR $pose;Start-Sleep -Milliseconds 700}
  XR 'head to 0 1.11 0 0 -80 0 1200';Start-Sleep -Milliseconds 1500;Shot 'still-turn-a'
  XR 'head to 0 1.11 0 0 80 0 2400';Start-Sleep -Milliseconds 1300;Shot 'still-turn-b';Start-Sleep -Milliseconds 1300
  XR @('stick l center','head to 0 1.11 0 0 -10 0 800');Start-Sleep -Seconds 2
  New-Item -ItemType File -Path $stop | Out-Null
  if(!$rec.WaitForExit(30000)){$rec.Kill();throw 'Recorder did not finish'}
  Write-Host "Recorded $mp4"
  Select-String -LiteralPath $addonLog -Pattern 'RT wrist shadow draw|Wrist shadow maps|composite recent' | Select-Object -Last 6 | % {Write-Host $_.Line}
}finally{
 if($ReviewEyes -and (Test-Path "$session\comfort.log")){Copy-Item -LiteralPath "$session\comfort.log" -Destination "$output\$Tag-comfort.log" -Force}
 if($ReviewEyes -and $PlayModules -and (Test-Path -LiteralPath $addonLog)){Get-Content -LiteralPath $addonLog -Tail 160 | Set-Content "$output\core.log"}
 if($ReviewEyes -and (Test-Path -LiteralPath $addonLog)){Select-String -LiteralPath $addonLog -Pattern 'tracking offset=|composite recent=|WRIST RIG' | Select-Object -Last 12 | ForEach-Object {$_.Line} | Set-Content "$output\$Tag-lamp.log"}
 if($game -and !$game.HasExited){try{TTR 'qqq'}catch{};if(!$game.WaitForExit(6000)){$game.Kill();[void]$game.WaitForExit(5000)}}
 foreach($proc in @(Get-Process ModOrganizer -ErrorAction SilentlyContinue | Where-Object {$_.Path -eq "$mo\ModOrganizer.exe" -and $_.StartTime -ge $started})){if(!$proc.WaitForExit(6000)){$null=$proc.CloseMainWindow();if(!$proc.WaitForExit(4000)){throw 'QA organizer still open'}}}
 foreach($file in $saved.Keys){if($null -ne $saved[$file]){[IO.File]::WriteAllBytes($file,$saved[$file])}else{[IO.File]::Delete($file)}}
 if($carLink){
  $junction=Get-Item -LiteralPath $carMod
  if($junction.LinkType -ne 'Junction' -or $junction.Target -ne $carSource){throw 'Unexpected QA vehicle link'}
  [IO.Directory]::Delete($carMod,$false)
 }
 foreach($d in $profile,$qaMod,$session){if(Test-Path -LiteralPath $d){if((Resolve-Path -LiteralPath $d).Path -ne $d){throw 'Unexpected cleanup path'};Remove-Item -LiteralPath $d -Recurse -Force}}
 [IO.File]::Delete($inbox);[IO.File]::Delete("$inbox.field-qa")
}
