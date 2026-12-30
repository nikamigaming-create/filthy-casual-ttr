$ErrorActionPreference='Stop'
. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 1
$before=(Get-Addon).lightingPrograms
Assert-Equal $before.worldCompiles 4 'Only flashlight caster shaders compile before first toggle'
Assert-Equal $before.lampCompiles 1 'Projected light compiles before first toggle'
for($cycle=0;$cycle -lt 3;$cycle++){
 Send-Game 'TogglePipBoyLight 1'|Out-Null;Start-Sleep -Milliseconds 250
 Assert-Equal (Get-Addon).worldLighting.lamp 1 'Light resumes rendering'
 Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Milliseconds 250
 $a=Get-Addon
 Assert-Equal $a.lightingPrograms.worldCompiles $before.worldCompiles 'Toggle does not recompile shadow programs'
 Assert-Equal $a.lightingPrograms.lampCompiles $before.lampCompiles 'Toggle does not recompile light program'
 Assert-Equal $a.lightingResources.cacheBytes 0 'Light off still releases geometry cache'
}
Send-Game 'TogglePipBoyLight 1'|Out-Null
& "$PSScriptRoot\wheel-fingers.ps1" -WithLight
# The wheel test reloads its fixture. Compiled programs must survive that too.
Send-Game 'TogglePipBoyLight 1'|Out-Null;Start-Sleep -Milliseconds 250
$a=Get-Addon
Assert-Equal $a.lightingPrograms.worldCompiles $before.worldCompiles 'Wheels and reload do not recompile shadow programs'
Assert-Equal $a.lightingPrograms.lampCompiles $before.lampCompiles 'Wheels and reload do not recompile light program'
@{passed=$true;worldCompiles=$a.lightingPrograms.worldCompiles;lampCompiles=$a.lightingPrograms.lampCompiles}|ConvertTo-Json|Set-Content "$script:Repo\work\ttr117\hitch-result.json"
Write-Output 'PASS repeated flashlight activation, wheel transitions and finger articulation without shader rebuilds'
