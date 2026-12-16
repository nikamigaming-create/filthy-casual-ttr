param([string]$Test='combined-vehicle-smoke.ps1',[int]$MaxSeconds=230,[switch]$Fresh,[switch]$NativeRender,[switch]$NativeUpscaler,[ValidatePattern('^[A-Za-z0-9 ._-]*$')][string]$UpstreamMod='',[switch]$NewFlightControls,[switch]$WithoutLocalVehicleAssets,[switch]$BighornerTack,[switch]$TackDisabled,[switch]$Pool,[ValidatePattern('^[A-Za-z0-9._-]+\.zip$')][string]$Archive='Filthy-Casual-TTR-1.8.0-beta.4-rc.3.zip',[switch]$DependencyOnly,[switch]$CarsOnly,[switch]$WornWrist,[ValidateSet(0,100,150,200)][int]$RenderScale=0)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
if(Get-Process FalloutNV -ErrorAction SilentlyContinue){throw 'Game running; refusing changes'}
$graphicsTest=$RenderScale -ne 0
if($graphicsTest -and (!$DependencyOnly -or ($NativeRender -eq $NativeUpscaler))){throw 'A graphics comparison needs dependency-only QA and one renderer'}
$graphicsControl=$graphicsTest -and $env:FC_GRAPHICS_QA_CONTROL -eq '1'
$previousGraphicsCase=$env:FC_GRAPHICS_QA_CASE
$previousReloadCase=$env:FC_RELOAD_QA_CASE
$mods='D:\TTWVR\MO2\mods';$stage="$mods\Filthy Casual Combined QA"
if($DependencyOnly){
 if($NewFlightControls -or $Pool -or $BighornerTack){throw 'Dependency-only QA cannot use private content'}
 $WithoutLocalVehicleAssets=$true
 $stage="$mods\Filthy Casual Dependency QA"
 if(Test-Path -LiteralPath $stage){throw 'Dependency-only QA stage already exists'}
}
New-Item -ItemType Directory -Force $stage|Out-Null
Expand-Archive -LiteralPath "$repo\outputs\$Archive" -DestinationPath $stage -Force
if($Test -in @('pool-wall-board.ps1','pool-board-cheat-film.ps1','eyebot-sunny-match.ps1')){
 $board="$repo\work\pool-scoreboard\mod"
 foreach($asset in 'Filthy Casual Pool Equipment.esp','meshes','textures'){
  Copy-Item -LiteralPath "$board\$asset" -Destination $stage -Recurse -Force
 }
}
$eyebotTest=$Test -in @('eyebot-native-capture.ps1','eyebot-native-menu.ps1','eyebot-sunny-match.ps1','eyebot-wrist-film.ps1','eyebot-outdoor-film.ps1','native-settings-runtime.ps1','native-settings-outdoor-film.ps1','native-outdoor-feature-film.ps1','robco-voice-qa.ps1','robco-voice-showcase.ps1')
$packagedEyebot=Test-Path -LiteralPath (Join-Path $stage 'RobCo Eyebot.esp')
if($eyebotTest -and !$packagedEyebot -and !$DependencyOnly){
 if($Test -in 'native-settings-runtime.ps1','native-settings-outdoor-film.ps1','native-outdoor-feature-film.ps1','robco-voice-qa.ps1','robco-voice-showcase.ps1'){
  $theme=Join-Path $mods 'Filthy Casual TTR - Native Settings Candidate\Textures\FilthyCasual\WristTheme.bin'
  $themeTarget=Join-Path $stage 'Textures\FilthyCasual\WristTheme.bin'
  New-Item -ItemType Directory -Force (Split-Path $themeTarget)|Out-Null
  Copy-Item -LiteralPath $theme -Destination $themeTarget -Force
 }
 if($Test -notin 'native-settings-runtime.ps1','native-settings-outdoor-film.ps1','native-outdoor-feature-film.ps1','robco-voice-qa.ps1','robco-voice-showcase.ps1'){
  Copy-Item -LiteralPath "$repo\work\eyebot\mod\menus" -Destination $stage -Recurse -Force
 }
 if($Test -in 'eyebot-wrist-film.ps1','eyebot-outdoor-film.ps1'){
  Copy-Item -LiteralPath "$repo\build\SeatedInput.dll" -Destination "$stage\NVSE\Plugins\SeatedControls\SeatedInput.dll" -Force
 }
 Copy-Item -LiteralPath "$repo\work\eyebot\mod\RobCo Eyebot.esp" -Destination $stage -Force
 Copy-Item -LiteralPath "$repo\work\eyebot\mod\meshes" -Destination $stage -Recurse -Force
 Copy-Item -LiteralPath "$repo\work\eyebot\mod\textures" -Destination $stage -Recurse -Force
 $voiceDll=if($Test -in 'robco-voice-qa.ps1','robco-voice-showcase.ps1'){'RobCoEyebotVoiceQA.dll'}else{'RobCoEyebot.dll'}
 Copy-Item -LiteralPath "$repo\build\eyebot\$voiceDll" -Destination "$stage\NVSE\Plugins\RobCoEyebot.dll" -Force
}
if($BighornerTack){
 Copy-Item "$repo\build\bighorner-tack\*" -Destination $stage -Recurse -Force
 Copy-Item "$repo\build\vehicle-vr\FilthyCasualVehicles.dll" -Destination "$stage\NVSE\Plugins" -Force
 Copy-Item "$repo\build\vehicle-vr\FilthyCasualVehiclesInput.dll" -Destination "$stage\NVSE\Plugins\FilthyCasualVehicles" -Force
}

if($Test -eq 'comfort-grab-runtime.ps1'){
 $ini="$stage\NVSE\Plugins\SeatedControls.ini"
 $text=[IO.File]::ReadAllText($ini)
 $text=[regex]::Replace($text,'(?m)^(CustomGrip|GripPress|GripRelease|Smoothing|SmoothingMs)=.*\r?\n','')
 $text=$text.Replace('[Hands]',"[Hands]`r`nCustomGrip=1`r`nGripPress=0.40`r`nGripRelease=0.20`r`nSmoothing=1`r`nSmoothingMs=12")
 [IO.File]::WriteAllText($ini,$text)
}
if($graphicsTest -and $env:FC_GRAPHICS_QA_TRACE -eq '1'){
 $lightingIni="$stage\NVSE\Plugins\SeatedControls.ini"
 [IO.File]::WriteAllText($lightingIni,[IO.File]::ReadAllText($lightingIni).Replace('[WristLight]',"[WristLight]`r`nTraceProjection=1"))
}
if($Test -eq 'ttr117-releasecheck.ps1'){
 $lightingIni="$stage\NVSE\Plugins\SeatedControls.ini"
 [IO.File]::WriteAllText($lightingIni,[IO.File]::ReadAllText($lightingIni).Replace('Shadows=0','Shadows=1').Replace('VolumetricLighting=0','VolumetricLighting=1'))
}
if($Test -in @('world-lighting-interior.ps1','indoor-lighting-runtime.ps1','saloon-lighting-runtime.ps1')){
 $lightingIni="$stage\NVSE\Plugins\SeatedControls.ini"
 $text=[IO.File]::ReadAllText($lightingIni).Replace('Shadows=0','Shadows=1').Replace('VolumetricLighting=0','VolumetricLighting=1')
 [IO.File]::WriteAllText($lightingIni,$text)
}
if($Test -in @('ttr117-finalcheck.ps1','ttr117-acceptance.ps1','lod-observation-runtime.ps1','shadow-budget-runtime.ps1','scene-lighting-regression.ps1','head-death-runtime.ps1','shadow-scene-runtime.ps1','grass-observation-runtime.ps1','shadow-stability-runtime.ps1','shadow-people-runtime.ps1','shadow-coverage-runtime.ps1','shadow-final-runtime.ps1','shadow-sampling-runtime.ps1','lighting-final-runtime.ps1')){
 $lightingIni="$stage\NVSE\Plugins\SeatedControls.ini"
 [IO.File]::WriteAllText($lightingIni,[IO.File]::ReadAllText($lightingIni).Replace('Shadows=0','Shadows=1'))
}
if($Test -in 'ttr117-road-runtime.ps1','current-road-contact-final.ps1','dependency-only-roadster.ps1','dependency-only-roadster-wheel.ps1'){
 $handlingIni="$stage\NVSE\Plugins\FilthyCasualVehicles.ini"
 $prefs=[IO.File]::ReadAllText($handlingIni).Replace("ExperimentalArcadeHandling=0","ExperimentalArcadeHandling=1")
 [IO.File]::WriteAllText($handlingIni,$prefs)
}
if($Test -like 'vehicle-glass*'){Add-Content -LiteralPath "$stage\NVSE\Plugins\FilthyCasualVehicles.ini" -Value "`r`n[Glass]`r`nExperimental=1"}
$pilotMesh="$stage\Meshes\PlayerVertibird\Creature\Vertibird\skeleton.nif"
$stagedMeshes=@()
if($NewFlightControls){
 $assetRoot="$repo\work\vehicle-current\current-assets\Meshes"
 foreach($f in Get-ChildItem -LiteralPath $assetRoot -Recurse -File -Filter '*.nif'){
  $target=Join-Path "$stage\Meshes" $f.FullName.Substring($assetRoot.Length+1)
  New-Item -ItemType Directory -Force (Split-Path $target)|Out-Null
  Copy-Item -LiteralPath $f.FullName -Destination $target -Force;$stagedMeshes+=,$target
 }
}elseif(Test-Path -LiteralPath $pilotMesh){Remove-Item -LiteralPath $pilotMesh}
$udf="$stage\NVSE\user_defined_functions";New-Item -ItemType Directory -Force $udf|Out-Null
if(!$DependencyOnly){Get-ChildItem "$mods\TTWVR - Vertibird Development\NVSE\user_defined_functions" -Filter '*.txt'|Copy-Item -Destination $udf -Force}
Get-ChildItem "$repo\tests\fixtures" -Filter '*.txt'|Copy-Item -Destination $udf -Force
$profile='D:\TTWVR\MO2\profiles\TTWVR - Addon QA';$source='D:\TTWVR\MO2\profiles\TTWVR - Filthy Casuals Vehicle Test'
$before=@{};foreach($n in 'modlist.txt','plugins.txt','loadorder.txt'){$before[$n]=[IO.File]::ReadAllBytes("$profile\$n")}
$override="$mods\..\overwrite\NVSE\Plugins\SeatedControls.ini.features.ini";$saved=[IO.File]::ReadAllBytes($override)
$iniBackups=@{}
foreach($f in @("$mods\..\overwrite\NVSE\Plugins\SeatedControls.ini","$mods\Filthy Casual TTR\NVSE\Plugins\SeatedControls.ini")){
 $iniBackups[$f]=if(Test-Path -LiteralPath $f){[IO.File]::ReadAllBytes($f)}else{$null}
}
try {
 if($DependencyOnly -and $eyebotTest -and !$packagedEyebot){throw 'Eyebot runtime test requires the recorder in the player ZIP'}
 $stageName=Split-Path -Leaf $stage
 $enable=@($stageName,'Filthy Casual Vehicles - Local Assets','Filthy Casual TTR','TTWVR','Vertibird Player Home - Pilot Inside','Vertibird Player Home TTW Patch 4.18c','Vertibird Player Home 4.18','Uhmatt Drivable Cars 8b')
 if($UpstreamMod){if(!(Test-Path -LiteralPath (Join-Path $mods ($UpstreamMod+'\NVSE\Plugins\TTWVR.dll')))){throw 'Upstream QA mod missing'};$enable=@($stageName,$UpstreamMod)+@($enable|Where-Object {$_ -ne $stageName})}
 if($NativeRender -and !$graphicsTest){$enable=@('TTWVR - Local Graphics')+@($enable|Where-Object {$_ -ne 'TTWVR - Local Graphics'})}
 if($Pool){$enable+=@('Filthy Casual Pool - Equipment Development','Pool Tables Of The Mojave')}
 if($WithoutLocalVehicleAssets){$enable=@($enable|Where-Object {$_ -ne 'Filthy Casual Vehicles - Local Assets'})}
 $lines=Get-Content "$source\modlist.txt"|Where-Object {$_.Length -lt 2 -or $_.Substring(1) -notin $enable}
 if($DependencyOnly){$enable=@($enable|Where-Object {$_ -ne 'Filthy Casual TTR'})}
 if($CarsOnly){
  $enable=@($enable|Where-Object {$_ -notlike '*Vertibird*'})
  $lines=$lines -replace '^\+(SUP NVSE|.*Vertibird.*)$','-$1'
 }
 $lines=$lines|ForEach-Object {if($_ -match '^\+.*(Development|Test|QA)' -or ($WithoutLocalVehicleAssets -and $_ -eq '+Filthy Casual Vehicles - Local Assets') -or ($DependencyOnly -and $_ -like '+Filthy Casual*')){'-'+$_.Substring(1)}else{$_}}
 if($graphicsTest){
  $lines=$lines -replace '^\+TTWVR - Local Graphics$', '-TTWVR - Local Graphics'
  $renderer=if($NativeRender){'Off'}else{'DLSS'}
  $baseGraphics=Join-Path $mods 'TTWVR\NVSE\Plugins\TTWVR\TTWVR.ini'
  $graphics=Get-Content -LiteralPath $baseGraphics -Raw
  $graphics=$graphics -replace '(?m)^Resolution=[^\r\n]*',"Resolution=$RenderScale%" -replace '(?m)^Upscaler=[^\r\n]*',"Upscaler=$renderer"
  $target=Join-Path $stage 'NVSE\Plugins\TTWVR\TTWVR.ini'
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target)|Out-Null
  [IO.File]::WriteAllText($target,$graphics)
  $env:FC_GRAPHICS_QA_CASE="$renderer-$RenderScale"
 }
 [IO.File]::WriteAllLines("$profile\modlist.txt",@($enable|ForEach-Object {'+'+$_})+@($lines))
 foreach($n in 'plugins.txt','loadorder.txt'){Copy-Item -LiteralPath "$source\$n" -Destination "$profile\$n" -Force}
 if($CarsOnly){
  foreach($n in 'plugins.txt','loadorder.txt'){
   $filtered=@([IO.File]::ReadAllLines("$profile\$n") | Where-Object {$_ -notmatch 'Vertibird'})
   [IO.File]::WriteAllLines("$profile\$n",$filtered)
  }
 }
 if($BighornerTack){
  Add-Content -LiteralPath "$profile\plugins.txt" -Value 'Filthy Casual Bighorner Tack.esp'
  Add-Content -LiteralPath "$profile\loadorder.txt" -Value 'Filthy Casual Bighorner Tack.esp'
 }

 if($eyebotTest -or $packagedEyebot){foreach($n in 'plugins.txt','loadorder.txt'){
  if('RobCo Eyebot.esp' -notin (Get-Content -LiteralPath "$profile\$n")){Add-Content -LiteralPath "$profile\$n" -Value 'RobCo Eyebot.esp'}
 }}
 if($Pool){foreach($n in 'plugins.txt','loadorder.txt'){foreach($esp in 'Pool Table Minigame.esp','Filthy Casual Pool.esp','Filthy Casual Pool Equipment.esp'){Add-Content -LiteralPath "$profile\$n" -Value $esp}}}
 $settings="[Setup]`r`nVersion=1`r`n[Features]`r`n"
 if($Fresh){$settings="[Setup]`r`nVersion=0`r`n"}else{
  foreach($key in 'SeatedHeight','WeaponWheel','ConsumableWheel','FingerGestures','Sprint','WorldPanels','Hints','ReloadMode','SeatedPouch','RecoveredMagazines','WeaponTutorial','MouthConsumption','EmptyBottles','GlassImpacts','WristLight','Driving','Flight','Riding','ControllerRemapping','ControlsBook'){$settings+="$key=1`r`n"}
 }
 if($Pool){$settings+="Pool=1`r`n"}
 if($graphicsControl){$settings=$settings.Replace("WristLight=1","WristLight=0")}
 if($TackDisabled){$settings=$settings.Replace("Riding=1","Riding=0")}
 [IO.File]::WriteAllText($override,$settings)
 $qa=@{ Test="$PSScriptRoot\$Test"; MaxSeconds=$MaxSeconds; DesktopLaunch=$true; NativeRender=$NativeRender; NativeUpscaler=$NativeUpscaler; WornWrist=$WornWrist }
 if($Test -eq 'reload-menu-direct.ps1'){
  $env:FC_RELOAD_QA_CASE=if($Fresh){'fresh'}else{'legacy'}
 }
 & "$repo\tests\run-qa.ps1" @qa
 if($Test -eq 'reload-menu-direct.ps1' -and $Fresh){
  $env:FC_RELOAD_QA_CASE='restart'
  & "$repo\tests\run-qa.ps1" @qa
 }
}finally{
 if($graphicsTest){$env:FC_GRAPHICS_QA_CASE=$previousGraphicsCase}
 if($Test -eq 'reload-menu-direct.ps1'){$env:FC_RELOAD_QA_CASE=$previousReloadCase}
 if($eyebotTest -and !$packagedEyebot -and !$DependencyOnly){
  foreach($rel in 'RobCo Eyebot.esp','NVSE\Plugins\RobCoEyebot.dll','meshes\RobCoEyebot\Recorder.nif','textures\RobCoEyebot\screen.dds','textures\RobCoEyebot\wrist-backing.dds','menus\prefabs\RobCoEyebot\wrist.xml','Textures\FilthyCasual\WristTheme.bin'){
   $fixture=Join-Path $stage $rel
   if(Test-Path -LiteralPath $fixture){Remove-Item -LiteralPath $fixture}
  }
 }
 foreach($mesh in $stagedMeshes){if(Test-Path -LiteralPath $mesh){Remove-Item -LiteralPath $mesh}}
 foreach($f in $iniBackups.Keys){if($null -ne $iniBackups[$f]){[IO.File]::WriteAllBytes($f,$iniBackups[$f])}elseif(Test-Path -LiteralPath $f){Remove-Item -LiteralPath $f}}
 foreach($n in $before.Keys){[IO.File]::WriteAllBytes("$profile\$n",$before[$n])}
 [IO.File]::WriteAllBytes($override,$saved)
 if($DependencyOnly -and (Resolve-Path -LiteralPath $stage).Path -eq 'D:\TTWVR\MO2\mods\Filthy Casual Dependency QA'){
  Remove-Item -LiteralPath $stage -Recurse -Force
 }
}
