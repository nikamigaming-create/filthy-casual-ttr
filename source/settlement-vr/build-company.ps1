param(
    [Parameter(Mandatory)][string]$Profile,
    [Parameter(Mandatory)][string]$Mods,
    [Parameter(Mandatory)][string]$GameData,
    [string]$OutputFolder
)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
if(!$OutputFolder){$OutputFolder=Join-Path $repo 'work\settlement-vr\company'}
$private=Join-Path $OutputFolder 'import'
$mod=Join-Path $OutputFolder 'mod'
& python -B "$PSScriptRoot\faction_company.py" --profile $Profile --mods $Mods --data $GameData --out $private
if($LASTEXITCODE){throw 'Faction catalog import failed'}
& "$PSScriptRoot\build.cmd"
if($LASTEXITCODE){throw 'Workshop bridge build failed'}
& "$repo\eyebot\build.cmd"
if($LASTEXITCODE){throw 'Device page build failed'}
$plugins=New-Item -ItemType Directory -Force "$mod\NVSE\Plugins"
$functions=New-Item -ItemType Directory -Force "$mod\NVSE\user_defined_functions\FilthyCasual\Forts"
Copy-Item -LiteralPath "$private\Filthy Casual Faction Company.esp" -Destination $mod
Copy-Item -LiteralPath "$repo\build\settlement-vr\FilthyCasualSettlements.dll","$repo\build\eyebot\FilthyCasualNativeSettings.dll" -Destination $plugins.FullName
foreach($udf in 'OpenCatalog','Company','GuardPost','ResidentRival'){
    Copy-Item -LiteralPath "$repo\native-scripts\FilthyCasual\Forts\$udf.txt" -Destination $functions.FullName
}
$archive=Join-Path $OutputFolder 'Filthy-Casual-Faction-Company-LOCAL.zip'
Compress-Archive -LiteralPath "$mod\Filthy Casual Faction Company.esp","$mod\NVSE" -DestinationPath $archive -Force
Write-Output $archive
