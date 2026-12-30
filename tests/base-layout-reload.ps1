. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -5 0','btn a press 150')
Send-Game @('load FC_Base_Fleet_Ready')|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 140');Start-Sleep -Milliseconds 500}
Park-Hands
Assert-Equal (Get-Native 'MenuMode') 0 'Final arranged save loads into gameplay'
$m=Get-Content "$script:Repo\work\base-fleet-ready.json" -Raw|ConvertFrom-Json
foreach($b in $m.buildings){
 $r='(StringToRef "'+$b.ref+'")';$p=@()
 for($i=0;$i -lt 4;$i++){$p+=Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$r+' '+$i)}
 Assert-Equal ($p[3] -eq 0 -and [math]::Abs($p[0]-$b.x) -lt 1 -and [math]::Abs($p[1]-$b.y) -lt 1 -and [math]::Abs($p[2]-$b.z) -lt 1) $true ('Saved layout: '+$b.base)
}
Assert-Equal ((Get-Native 'player.GetAV InventoryWeight') -lt (Get-Native 'player.GetAV CarryWeight')) $true 'Player remains unencumbered'
Assert-Equal (Get-Native 'player.GetDead') 0 'Player alive in finished base'
Assert-Equal ((Get-Native 'Call aaaWFBenchCountFN SpareParts') -ge 10000) $true 'Building supplies retained after layout work'
Assert-Equal (Get-Native 'J3XAlphaSquadGlobalCommand') 1 'Troops remain on guard'
$outside=Get-Native 'player.GetParentCell'
$door='(StringToRef "'+$m.headquartersDoor.ref+'")'
Send-Game @('player.SetGhost 1')|Out-Null
Get-Native ('Call (CompileScript "FCReadyActivate.txt") '+$door)|Out-Null;Start-Sleep -Seconds 4
Assert-Equal ((Get-Native 'player.GetParentCell') -ne $outside) $true 'Saved headquarters door enters furnished interior'
$exit=Get-Native 'Call (CompileScript "FCSettlementFind.txt") aaaSettlementPlayerHomeInDoor'
$r='(StringToRef "'+('{0:X8}' -f $exit)+'")'
Get-Native ('Call (CompileScript "FCReadyActivate.txt") '+$r)|Out-Null;Start-Sleep -Seconds 4
Assert-Equal (Get-Native 'player.GetParentCell') $outside 'Saved headquarters returns outdoors'
Write-Output 'PASS: FINAL BASE LAYOUT RELOAD'
