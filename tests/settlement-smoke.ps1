. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_Vehicles_Stocked')|Out-Null
Start-Sleep -Seconds 10
for($i=0;$i -lt 8 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 700}
Park-Hands
Assert-Equal ((Get-Native 'GetModIndex "Wasteland Forts.esm"') -lt 255) $true 'Wasteland Forts loaded'
Assert-Equal ((Get-Native 'GetModIndex "WF Addon - TTW.esp"') -lt 255) $true 'TTW settlement addon loaded'
Assert-Equal (Get-Native 'player.GetDead') 0 'Settlement character alive'
$state=[ordered]@{pid=(Get-Addon).pid;menu=(Get-Addon).menu;x=(Get-Native 'player.GetPos X');y=(Get-Native 'player.GetPos Y');z=(Get-Native 'player.GetPos Z')}
$state|ConvertTo-Json|Set-Content "$script:Repo\work\settlement-vr\startup.json"
Save-Eyes 'settlement-startup'
Write-Output ($state|ConvertTo-Json -Compress)
