. "$PSScriptRoot\runtime-helpers.ps1"
$done="$script:Repo\work\pool-equipment\inspect-done.txt"
if(Test-Path -LiteralPath $done){Remove-Item -LiteralPath $done}
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -15 0')
Start-Sleep -Seconds 5
Send-Game @('load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
for($i=0;$i -lt 3 -and (Get-Addon).nativeTopMenu -eq 1001;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 600}
Park-Hands
Send-Game @('coc GSProspectorSaloonInterior')|Out-Null
Start-Sleep -Seconds 5
Send-Game @('player.MoveTo 00107D7B 0 -160 -24','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
$a=Get-Addon
$a|ConvertTo-Json -Depth 16|Set-Content "$script:Repo\work\pool-equipment\inspect-addon.json"
foreach($e in @('MenuMode','player.GetDead','player.IsInCombat','player.IsWeaponOut','player.GetParentCell','Call ({ref t} => t.GetParentCell) (StringToRef "00107D7B")')){Write-Output "$e : $(Get-Native $e)"}
Write-Output 'READY FOR NATIVE INSPECTION'
$deadline=[DateTime]::UtcNow.AddSeconds(130)
while(!(Test-Path -LiteralPath $done) -and [DateTime]::UtcNow -lt $deadline){Start-Sleep -Milliseconds 250}
