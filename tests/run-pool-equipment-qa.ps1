param([string]$Test="$PSScriptRoot\pool-equipment-smoke.ps1",[int]$MaxSeconds=140)
$ErrorActionPreference='Stop'
if(Get-Process FalloutNV -ErrorAction SilentlyContinue){throw 'A game is running'}
$profile='D:\TTWVR\MO2\profiles\TTWVR - Addon QA'
$backup=Join-Path (Split-Path $PSScriptRoot -Parent) 'work\pool-equipment\profile-backup'
New-Item -ItemType Directory -Force $backup|Out-Null
foreach($n in 'modlist.txt','plugins.txt','loadorder.txt'){Copy-Item -LiteralPath "$profile\$n" -Destination "$backup\$n" -Force}
try{
 $p="$profile\modlist.txt";$lines=@(Get-Content -LiteralPath $p | Where-Object {$_ -notmatch '^[+-]Filthy Casual Pool - Equipment Development$'})
 [IO.File]::WriteAllLines($p,@('+Filthy Casual Pool - Equipment Development')+$lines)
 foreach($n in 'plugins.txt','loadorder.txt'){
  $p="$profile\$n";$lines=@(Get-Content -LiteralPath $p | Where-Object {$_ -ne 'Filthy Casual Pool Equipment.esp'})
  [IO.File]::WriteAllLines($p,$lines+@('Filthy Casual Pool Equipment.esp'))
 }
 & "$PSScriptRoot\run-qa.ps1" -Test $Test -MaxSeconds $MaxSeconds -DesktopLaunch
}finally{foreach($n in 'modlist.txt','plugins.txt','loadorder.txt'){Copy-Item -LiteralPath "$backup\$n" -Destination "$profile\$n" -Force}}
