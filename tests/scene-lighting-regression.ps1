# One bounded session: exterior movement, all switch combinations, lamp alone,
# and native indoor point lights. No saves or global runtime changes.
& "$PSScriptRoot\shadow-scene-runtime.ps1"
. "$PSScriptRoot\world-lighting-runtime.ps1"
Send-Game @('coc GSProspectorSaloonInterior','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 8
Lighting 1
Park-Hands
Send-XR 'head pose 0 1.1 0 0 -10 0'
Start-Sleep -Seconds 2
$a=Get-Addon
Assert-Equal ($a.worldLighting.roomMaps -gt 0) $true 'Saloon native lights cast shadows'
Assert-Equal $a.worldLighting.sun 0 'Saloon has no exterior sun pass'
Assert-Equal $a.worldLighting.failures 0 'Combined renderer integrity'
Save-Eyes 'scene-lighting-saloon'|Out-Null
$a|Select-Object pid,worldLighting,shadowBudget|ConvertTo-Json -Depth 5|Set-Content "$script:Repo\work\scene-lighting-regression.json"
Write-Output 'PASS combined scene lighting regression; physical headset acceptance remains separate.'
