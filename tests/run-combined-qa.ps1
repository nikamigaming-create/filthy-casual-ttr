param([string]$Test='combined-vehicle-smoke.ps1',[int]$MaxSeconds=230,[switch]$Fresh,[ValidatePattern('^[A-Za-z0-9 ._-]*$')][string]$UpstreamMod='',[switch]$NewFlightControls,[ValidatePattern('^[A-Za-z0-9._-]+\.zip$')][string]$Archive='Filthy-Casual-TTR-1.8.0-beta.4-rc.3.zip')
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
if(Get-Process FalloutNV -ErrorAction SilentlyContinue){throw 'Game running; refusing changes'}
$mods='D:\TTWVR\MO2\mods';$stage="$mods\Filthy Casual Combined QA"
New-Item -ItemType Directory -Force $stage|Out-Null
Expand-Archive -LiteralPath "$repo\outputs\$Archive" -DestinationPath $stage -Force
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
Get-ChildItem "$mods\TTWVR - Vertibird Development\NVSE\user_defined_functions" -Filter '*.txt'|Copy-Item -Destination $udf -Force
Get-ChildItem "$repo\tests\fixtures" -Filter '*.txt'|Copy-Item -Destination $udf -Force
$profile='D:\TTWVR\MO2\profiles\TTWVR - Addon QA';$source='D:\TTWVR\MO2\profiles\TTWVR - Filthy Casuals Vehicle Test'
$before=@{};foreach($n in 'modlist.txt','plugins.txt','loadorder.txt'){$before[$n]=[IO.File]::ReadAllBytes("$profile\$n")}
$override="$mods\..\overwrite\NVSE\Plugins\SeatedControls.ini.features.ini";$saved=[IO.File]::ReadAllBytes($override)
$iniBackups=@{}
foreach($f in @("$mods\..\overwrite\NVSE\Plugins\SeatedControls.ini","$mods\Filthy Casual TTR\NVSE\Plugins\SeatedControls.ini")){
 $iniBackups[$f]=if(Test-Path -LiteralPath $f){[IO.File]::ReadAllBytes($f)}else{$null}
}
try {
 $enable=@('Filthy Casual Combined QA','Filthy Casual Vehicles - Local Assets','Filthy Casual TTR','TTWVR','Vertibird Player Home - Pilot Inside','Vertibird Player Home TTW Patch 4.18c','Vertibird Player Home 4.18','Uhmatt Drivable Cars 8b')
 if($UpstreamMod){if(!(Test-Path -LiteralPath (Join-Path $mods ($UpstreamMod+'\NVSE\Plugins\TTWVR.dll')))){throw 'Upstream QA mod missing'};$enable=@('Filthy Casual Combined QA',$UpstreamMod)+@($enable|Where-Object {$_ -ne 'Filthy Casual Combined QA'})}
 $lines=Get-Content "$source\modlist.txt"|Where-Object {$_.Length -lt 2 -or $_.Substring(1) -notin $enable}
 $lines=$lines|ForEach-Object {if($_ -match '^\+.*(Development|Test|QA)'){'-'+$_.Substring(1)}else{$_}}
 [IO.File]::WriteAllLines("$profile\modlist.txt",@($enable|ForEach-Object {'+'+$_})+@($lines))
 foreach($n in 'plugins.txt','loadorder.txt'){Copy-Item -LiteralPath "$source\$n" -Destination "$profile\$n" -Force}
 $settings="[Setup]`r`nVersion=1`r`n[Features]`r`n"
 if($Fresh){$settings="[Setup]`r`nVersion=0`r`n"}else{
  foreach($key in 'SeatedHeight','WeaponWheel','ConsumableWheel','FingerGestures','Sprint','WorldPanels','Hints','ReloadMode','SeatedPouch','RecoveredMagazines','WeaponTutorial','MouthConsumption','EmptyBottles','GlassImpacts','WristLight','Driving','Flight','Riding','ControllerRemapping','ControlsBook'){$settings+="$key=1`r`n"}
 }
 [IO.File]::WriteAllText($override,$settings)
 & "$repo\tests\run-qa.ps1" -Test "$PSScriptRoot\$Test" -MaxSeconds $MaxSeconds -DesktopLaunch
}finally{
 foreach($mesh in $stagedMeshes){if(Test-Path -LiteralPath $mesh){Remove-Item -LiteralPath $mesh}}
 foreach($f in $iniBackups.Keys){if($null -ne $iniBackups[$f]){[IO.File]::WriteAllBytes($f,$iniBackups[$f])}elseif(Test-Path -LiteralPath $f){Remove-Item -LiteralPath $f}}
 foreach($n in $before.Keys){[IO.File]::WriteAllBytes("$profile\$n",$before[$n])}
 [IO.File]::WriteAllBytes($override,$saved)
}
