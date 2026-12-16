. "$PSScriptRoot\runtime-helpers.ps1"
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -12 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null
Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0')|Out-Null
Start-Sleep -Seconds 3
$a=Get-Addon
Assert-Equal $a.heightMenu $false 'Scene evidence has no settings overlay'
Assert-Equal $a.worldLighting.requested 1 'Scene check uses shadows without volumetrics'
& 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' "$PSScriptRoot\grass-layout-probe.py"
if($LASTEXITCODE){throw 'Grass observation failed'}
