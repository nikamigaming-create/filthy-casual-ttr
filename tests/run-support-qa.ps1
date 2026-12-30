param([int]$MaxSeconds=110,[ValidateSet(0,1)][int]$Enabled=1)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
if(Get-Process FalloutNV -ErrorAction SilentlyContinue){throw 'Game running; not changing test profile'}
$qa='D:\TTWVR\MO2\mods\Filthy Casual Support Diagnostics QA'
$plugins=Join-Path $qa 'NVSE\Plugins'
New-Item -ItemType Directory -Force $plugins | Out-Null
Copy-Item -LiteralPath "$repo\build\support\000_FilthyCasualsSupport.dll" -Destination $plugins -Force
$support='D:\SteamLibrary\steamapps\common\Fallout New Vegas\FilthyCasuals-Support.log'
$oldLog=if(Test-Path -LiteralPath $support){(Get-FileHash -LiteralPath $support).Hash}else{''}
$oldExpected=$env:FC_SUPPORT_QA_ENABLED
$env:FC_SUPPORT_QA_ENABLED=[string]$Enabled
$profile='D:\TTWVR\MO2\profiles\TTWVR - Addon QA'
$modlist=Join-Path $profile 'modlist.txt';$pluginList=Join-Path $profile 'plugins.txt'
$before=[IO.File]::ReadAllBytes($modlist);$beforePlugins=[IO.File]::ReadAllBytes($pluginList)
$allowed=@('Filthy Casual TTR','TTWVR','UIO','kNVSE','Stewie Settings','Stewie Tweaks','ShowOff Settings','ShowOff NVSE','JohnnyGuitar Settings','JohnnyGuitar NVSE','JIP LN Settings','JIP LN NVSE','TTW NVSE','YUPTTW 13.9.1','Tale of Two Wastelands 3.4')
try{
 $lines=@($(if($Enabled){'+'}else{'-'})+'Filthy Casual Support Diagnostics QA')
 foreach($line in [IO.File]::ReadAllLines($modlist)){
  if($line -match '^[+-](.+)$'){$name=$Matches[1];if($name -eq 'Filthy Casual Support Diagnostics QA'){continue};$lines+=($(if($allowed -contains $name){'+'}else{'-'})+$name)}else{$lines+=$line}
 }
 [IO.File]::WriteAllLines($modlist,$lines)
 $masters=@([IO.File]::ReadAllLines($pluginList)|Where-Object {$_ -match '\.esm$'})
 [IO.File]::WriteAllLines($pluginList,$masters)
 [IO.File]::WriteAllLines("$repo\evidence\support-test-modlist.txt",$lines)
 & "$PSScriptRoot\run-qa.ps1" -Test "$PSScriptRoot\support-runtime.ps1" -MaxSeconds $MaxSeconds -DesktopLaunch
 if(!$Enabled){$after=if(Test-Path -LiteralPath $support){(Get-FileHash -LiteralPath $support).Hash}else{''};if($after -ne $oldLog){throw 'Disabled diagnostics changed the support log'};Write-Output 'PASS: disabled plugin left support log byte-for-byte unchanged'}
}finally{
 $env:FC_SUPPORT_QA_ENABLED=$oldExpected
 [IO.File]::WriteAllBytes($modlist,$before);[IO.File]::WriteAllBytes($pluginList,$beforePlugins)
}
