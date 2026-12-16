. "$PSScriptRoot/runtime-helpers.ps1"
$qa='C:/Users/Developer/Documents/Codex/2026-11-07/ho/current-showcase/quest-driver-qa'
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 6
Send-Game 'TogglePipBoy 1002' | Out-Null
$gameId=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
$baseArgs=@('106ed44:28','1095484:48')
$vt= & python "$qa/full-menu-inspect.py" $gameId @baseArgs
$vt | Set-Content "$qa/full-menu-vtbl.txt"
$tile=($vt[0] -split "'")[13]
& python "$qa/full-menu-inspect.py" $gameId ($tile+':460') 'a1dc70:115' 'a1dd90:20' '586150:16' | Set-Content "$qa/full-menu-factory.txt"
$stop=(Get-Date).AddSeconds(130)
while((Get-Date) -lt $stop -and !(Test-Path "$qa/finish-menu-trace.flag")){Start-Sleep -Seconds 2}
