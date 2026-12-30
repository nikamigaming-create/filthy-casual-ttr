param([switch]$KeepSettings)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
if(Get-Process FalloutNV -ErrorAction SilentlyContinue){throw 'Game running; not replacing files'}
$qa='D:\TTWVR\MO2\mods\Filthy Casual Feature Setup QA'
$plugins=Join-Path $qa 'NVSE\Plugins'
$layer=Join-Path $plugins 'SeatedControls'
New-Item -ItemType Directory -Force $plugins,$layer | Out-Null
Copy-Item -LiteralPath "$repo\build\SeatedControls.dll" -Destination $plugins -Force
Copy-Item -LiteralPath "$repo\build\SeatedInput.dll","$repo\SeatedInput.json" -Destination $layer -Force
Copy-Item -LiteralPath "$repo\SeatedControls.ini" -Destination $plugins -Force
$udf=Join-Path $qa 'NVSE\user_defined_functions\FilthyCasual';New-Item -ItemType Directory -Force $udf|Out-Null
Get-ChildItem "$repo\native-scripts\FilthyCasual" -Filter '*.txt'|Copy-Item -Destination $udf -Force
if(!(Test-Path "$layer\Controls")){Copy-Item -LiteralPath "$repo\assets\controls" -Destination "$layer\Controls" -Recurse}
$settings="$plugins\SeatedControls.ini.features.ini"
if(!$KeepSettings){[IO.File]::WriteAllText($settings,"[Setup]`r`nVersion=0`r`n")}
$modlist='D:\TTWVR\MO2\profiles\TTWVR - Addon QA\modlist.txt'
$before=[IO.File]::ReadAllBytes($modlist)
$override='D:\TTWVR\MO2\overwrite\NVSE\Plugins\SeatedControls.ini.features.ini'
$overrideBefore=if(Test-Path -LiteralPath $override){[IO.File]::ReadAllBytes($override)}else{$null}
try {
 if(!$KeepSettings){[IO.File]::WriteAllText($override,"[Setup]`r`nVersion=0`r`n")}
 $text=[IO.File]::ReadAllText($modlist)
 $text=$text.Replace('+Filthy Casual Pool','-Filthy Casual Pool')
 [IO.File]::WriteAllText($modlist,"+Filthy Casual Feature Setup QA`r`n"+$text)
 & "$PSScriptRoot\run-qa.ps1" -Test "$PSScriptRoot\feature-setup-runtime.ps1" -MaxSeconds 150 -DesktopLaunch
}finally{[IO.File]::WriteAllBytes($modlist,$before);if($null -ne $overrideBefore){[IO.File]::WriteAllBytes($override,$overrideBefore)}elseif(Test-Path -LiteralPath $override){Remove-Item -LiteralPath $override}}
