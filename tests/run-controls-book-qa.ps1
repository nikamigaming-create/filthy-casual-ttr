param([int]$MaxSeconds=180,[string]$Test='controls-book-runtime.ps1',[switch]$SprintLamp)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
if(Get-Process FalloutNV -ErrorAction SilentlyContinue){throw 'Game running; not replacing files'}
if(!(Test-Path -LiteralPath "$repo\build\controls-book\textures\FilthyCasual\Book\back-cover.dds")){throw 'Book back-cover texture missing'}
$qa='D:\TTWVR\MO2\mods\Filthy Casual Feature Setup QA'
$plugins=Join-Path $qa 'NVSE\Plugins';$layer=Join-Path $plugins 'SeatedControls'
New-Item -ItemType Directory -Force $plugins,$layer | Out-Null
Copy-Item -LiteralPath "$repo\build\SeatedControls.dll" -Destination $plugins -Force
Copy-Item -LiteralPath "$repo\build\SeatedInput.dll","$repo\SeatedInput.json" -Destination $layer -Force
Copy-Item -LiteralPath "$repo\SeatedControls.ini" -Destination $plugins -Force
$udf=Join-Path $qa 'NVSE\user_defined_functions\FilthyCasual';New-Item -ItemType Directory -Force $udf|Out-Null
Get-ChildItem "$repo\native-scripts\FilthyCasual" -Filter '*.txt'|Copy-Item -Destination $udf -Force
Copy-Item -LiteralPath "$repo\build\controls-book\Filthy Casual Controls Book.esp" -Destination $qa -Force
foreach($folder in 'meshes','textures'){Copy-Item -LiteralPath "$repo\build\controls-book\$folder" -Destination $qa -Recurse -Force}
[IO.File]::WriteAllText("$plugins\SeatedControls.ini.features.ini","[Setup]`r`nVersion=1`r`n[Features]`r`nControlsBook=1`r`n")
$profile='D:\TTWVR\MO2\profiles\TTWVR - Addon QA'
$modlist=Join-Path $profile 'modlist.txt';$pluginList=Join-Path $profile 'plugins.txt'
$featureText="[Setup]`r`nVersion=1`r`n[Features]`r`nControlsBook=1`r`n"
if($SprintLamp){$featureText+="Sprint=1`r`nWristLight=1`r`n";foreach($folder in 'meshes','textures'){Copy-Item -LiteralPath "$repo\build\wrist-light-assets\$folder" -Destination $qa -Recurse -Force}}
$before=[IO.File]::ReadAllBytes($modlist);$beforePlugins=[IO.File]::ReadAllBytes($pluginList)
$override='D:\TTWVR\MO2\overwrite\NVSE\Plugins\SeatedControls.ini.features.ini'
$overrideBefore=if(Test-Path -LiteralPath $override){[IO.File]::ReadAllBytes($override)}else{$null}
try {
 [IO.File]::WriteAllText($override,$featureText)
 $text=[IO.File]::ReadAllText($modlist).Replace('+Filthy Casual Pool','-Filthy Casual Pool')
 [IO.File]::WriteAllText($modlist,"+Filthy Casual Feature Setup QA`r`n"+$text)
 [IO.File]::WriteAllText($pluginList,[IO.File]::ReadAllText($pluginList)+"`r`nFilthy Casual Controls Book.esp`r`n")
 & "$PSScriptRoot\run-qa.ps1" -Test "$PSScriptRoot\$Test" -MaxSeconds $MaxSeconds -DesktopLaunch
}finally{[IO.File]::WriteAllBytes($modlist,$before);[IO.File]::WriteAllBytes($pluginList,$beforePlugins);if($null -ne $overrideBefore){[IO.File]::WriteAllBytes($override,$overrideBefore)}elseif(Test-Path -LiteralPath $override){Remove-Item -LiteralPath $override}}
