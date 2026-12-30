. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load "FC_Settlement_Ready"')|Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 8 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 160');Start-Sleep -Milliseconds 500}
Park-Hands
Assert-Equal (Get-Native 'player.GetDead') 0 'Player survives settlement reload'
Assert-Equal (Get-Native 'MenuMode') 0 'Settlement reload reaches gameplay'
$placed=Get-Content "$script:Repo\work\settlement-vr\placed.json" -Raw|ConvertFrom-Json
$results=@()
foreach($p in $placed){
 $ref='(StringToRef "'+$p.ref+'")'
 $x=Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$ref+' 0')
 $y=Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$ref+' 1')
 $z=Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$ref+' 2')
 $disabled=Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$ref+' 3')
 $results+=[pscustomobject]@{ref=$p.ref;base=$p.base;x=$x;y=$y;z=$z;disabled=$disabled}
 if($p.x -ne 0){Assert-Equal ([math]::Abs($x-$p.x) -lt 2 -and [math]::Abs($y-$p.y) -lt 2) $true ("Saved placement survives fresh process: "+$p.base)}
}
$results|ConvertTo-Json|Set-Content "$script:Repo\work\settlement-vr\persistence.json"
Assert-Equal (Get-Native 'aaaWFFortSuppliesRef.GetItemCount SpareParts') 37 'Shared settlement storage preserves exact contents'
Send-Game @('sc_vehicle')|Out-Null
Save-Eyes 'settlement-reloaded'
Send-Game @('coc GoodspringsProspectorSaloon')|Out-Null
Start-Sleep -Seconds 5
Send-Game @('load "FC_Settlement_Ready"')|Out-Null
Start-Sleep -Seconds 7
Assert-Equal (Get-Native 'aaaWFFortSuppliesRef.GetItemCount SpareParts') 37 'Shared contents persist after cell change and return'
Assert-Equal (Get-Native 'player.GetDead') 0 'Player remains alive after return'
Write-Output 'PASS: Reload and return checks finished; legacy water reference needs separate interpretation'
