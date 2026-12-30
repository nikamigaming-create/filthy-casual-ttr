. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -15 0')
Send-Game @('scof "FC-pool-equipment-compile.txt"','load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
for($i=0;$i -lt 3 -and (Get-Addon).nativeTopMenu -eq 1001;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 600}
$probes=Get-Content "$script:Repo\work\pool-equipment\compile-probes.json" -Raw|ConvertFrom-Json
$results=@()
foreach($p in $probes){
 $ok=Get-Native ('CompileScript "FCPoolCompileProbe/'+$p.name+'"')
 $results+=@{name=$p.name;line=$p.line;last=$p.last;ok=($ok -ne 0)}
 if(!$ok){Write-Output "FIRST FAILED line $($p.line): $($p.last)";break}
}
$results|ConvertTo-Json -Depth 5|Set-Content "$script:Repo\work\pool-equipment\compile-results.json"
Park-Hands
Send-Game @('coc GSProspectorSaloonInterior')|Out-Null
Start-Sleep -Seconds 4
Send-Game @('Call (CompileScript "FilthyCasualPool/Init.txt")','player.MoveTo 00107D7B 0 -160 -24','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 3
$eq=Get-Content "$script:Session\pool-equipment.json" -Raw|ConvertFrom-Json
$eq|ConvertTo-Json -Depth 12|Set-Content "$script:Repo\work\pool-equipment\first-live.json"
Write-Output "Loaded roots: $(@($eq.items|Where-Object valid).Count)"
Save-Eyes 'pool-equipment-first'
