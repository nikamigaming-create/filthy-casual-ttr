$env:FC_FLEET_IDS='00E6BC,0010A8,00EC79,00E3DC,00D80D,014CF5'
$env:FC_STOP_PROBE='1'
& "$PSScriptRoot\fleet-runtime-check.ps1"
Copy-Item "$PSScriptRoot\..\work\fleet-runtime-results.json" "$PSScriptRoot\..\work\fleet-tyre-results.json"
$env:FC_FLEET_IDS='';$env:FC_STOP_PROBE=''
& "$PSScriptRoot\current-fleet-exteriors.ps1"
