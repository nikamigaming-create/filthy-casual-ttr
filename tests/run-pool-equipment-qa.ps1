param([string]$Test="$PSScriptRoot\pool-equipment-smoke.ps1",[int]$MaxSeconds=140,[string]$CoreDll="")
$ErrorActionPreference='Stop'
if(Get-Process FalloutNV -ErrorAction SilentlyContinue){throw 'A game is running'}
$repo=Split-Path $PSScriptRoot -Parent
$profile='D:\TTWVR\MO2\profiles\TTWVR - Addon QA'
$backup=Join-Path $repo 'work\pool-equipment\profile-backup'
New-Item -ItemType Directory -Force $backup|Out-Null
foreach($n in 'modlist.txt','plugins.txt','loadorder.txt'){Copy-Item -LiteralPath "$profile\$n" -Destination "$backup\$n" -Force}
$override='D:\TTWVR\MO2\overwrite\NVSE\Plugins\SeatedControls.ini.features.ini'
$savedFeatures=if(Test-Path -LiteralPath $override){[IO.File]::ReadAllBytes($override)}else{$null}
$coreMod='D:\TTWVR\MO2\mods\Filthy Casual TTR\NVSE\Plugins'
$savedCore=[IO.File]::ReadAllBytes("$coreMod\SeatedControls.dll")
$savedInput=[IO.File]::ReadAllBytes("$coreMod\SeatedControls\SeatedInput.dll")
$savedIni=[IO.File]::ReadAllBytes("$coreMod\SeatedControls.ini")
$ttrState=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV\TTWVR.state'
$savedTtrState=if(Test-Path -LiteralPath $ttrState){[IO.File]::ReadAllBytes($ttrState)}else{$null}
try{
 if(!$CoreDll){$CoreDll="$repo\build\SeatedControls.dll"}; Copy-Item -LiteralPath $CoreDll -Destination "$coreMod\SeatedControls.dll" -Force
 Copy-Item -LiteralPath "$repo\build\SeatedInput.dll" -Destination "$coreMod\SeatedControls\SeatedInput.dll" -Force
 $iniText=[IO.File]::ReadAllText("$coreMod\SeatedControls.ini")
 $iniText=[regex]::Replace($iniText,'(?m)^HeightOffsetCm=.*$','HeightOffsetCm=55.0')
 [IO.File]::WriteAllText("$coreMod\SeatedControls.ini",$iniText)
 if($null -ne $savedFeatures){
  $ft=[IO.File]::ReadAllText($override).Replace('Pool=0','Pool=1')
  [IO.File]::WriteAllText($override,$ft)
 }
 $p="$profile\modlist.txt";$lines=@(Get-Content -LiteralPath $p | Where-Object {$_ -notmatch '^[+-]Filthy Casual Pool - Equipment Development$'})
 [IO.File]::WriteAllLines($p,@('+Filthy Casual Pool - Equipment Development')+$lines)
 foreach($n in 'plugins.txt','loadorder.txt'){
  $p="$profile\$n";$lines=@(Get-Content -LiteralPath $p | Where-Object {$_ -notin @('Filthy Casual Pool.esp','Filthy Casual Pool Equipment.esp')})
  [IO.File]::WriteAllLines($p,$lines+@('Filthy Casual Pool.esp','Filthy Casual Pool Equipment.esp'))
 }
 & "$PSScriptRoot\run-qa.ps1" -Test $Test -MaxSeconds $MaxSeconds -DesktopLaunch
}finally{
 [IO.File]::WriteAllBytes("$coreMod\SeatedControls.dll",$savedCore)
 [IO.File]::WriteAllBytes("$coreMod\SeatedControls\SeatedInput.dll",$savedInput)
 [IO.File]::WriteAllBytes("$coreMod\SeatedControls.ini",$savedIni)
 if($null -ne $savedTtrState){[IO.File]::WriteAllBytes($ttrState,$savedTtrState)}
 if($null -ne $savedFeatures){[IO.File]::WriteAllBytes($override,$savedFeatures)}
 foreach($n in 'modlist.txt','plugins.txt','loadorder.txt'){Copy-Item -LiteralPath "$backup\$n" -Destination "$profile\$n" -Force}
}
