. "$PSScriptRoot\runtime-helpers.ps1"
Send-Game @('scof "FC-pool-compile.txt"','expr CompileScript "FilthyCasualPool/Close.txt" 1','expr CompileScript "FilthyCasualPool/Start.txt" 1') | Write-Output
Start-Sleep -Seconds 1
Get-Content 'D:\SteamLibrary\steamapps\common\Fallout New Vegas\FC-pool-compile.txt' -ErrorAction SilentlyContinue
