. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_Settlement_PlayerBase')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 500}
Park-Hands
Assert-Equal (Get-Native 'MenuMode') 0 'Settlement draft loads into gameplay'
Send-Game @('set aaaWFBuildGround to 1','set GameHour to 14','player.AddItem SpareParts 1000','player.AddItem TMMiscWood 1000','player.AddItem aaaWFStone 1000','player.AddItem TMMiscCloth 1000','player.AddItem TMMiscGlass 1000','player.AddItem ScrapElectronics 1000')|Out-Null
$placed=@()
function Build-Plan([string]$plan,[string]$base,[double]$x,[double]$y) {
 Assert-Equal (Get-Native 'player.GetDead') 0 'Builder is alive before placement'
 Send-Game @("player.AddItem $plan 1","player.SetPos X $x","player.SetPos Y $y",'player.SetAngle Z 0','set aaaWFBuildCat to 6')|Out-Null
 Assert-Equal (Get-Native 'Call aaaWFBuildCatFN 0') 1 'Native Fort Plans category opened'
 Start-Sleep -Milliseconds 650
 $target=Get-Native ("ListGetFormIndex aaaWFFortPlanItems $plan")
 if($target -lt 0){throw "Plan absent: $plan"}
 for($attempt=0;$attempt -lt 15;$attempt++){
  Assert-Equal (Get-Native 'player.GetDead') 0 'Builder remains alive'
  $index=Get-Native 'aaaObjectPlaceingQuest.FormListIndex'
  if($index -eq $target){break}
  Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 120
  Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 520
 }
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $target ("Selected $plan through VR navigation")
 Start-Sleep -Seconds 1
 Send-XR @('btn a press 140');Start-Sleep -Milliseconds 1300
 Send-XR @('btn a press 140');Start-Sleep -Seconds 4
 for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 140');Start-Sleep -Milliseconds 600}
 $ref=Get-Native ("Call (CompileScript `"FCSettlementFind.txt`") $base")
 Assert-Equal ($ref -ne 0) $true ("Native placed object exists: $base")
 $hex=('{0:X8}' -f ([long]$ref -band 4294967295))
 $script:placed+= [pscustomobject]@{plan=$plan;base=$base;ref=$hex;x=(Get-Native ('Call (CompileScript "FCSettlementValue.txt") (StringToRef "'+$hex+'") 0'));y=(Get-Native ('Call (CompileScript "FCSettlementValue.txt") (StringToRef "'+$hex+'") 1'));z=(Get-Native ('Call (CompileScript "FCSettlementValue.txt") (StringToRef "'+$hex+'") 2'))}
 Send-XR @('btn b press 1400');Start-Sleep -Milliseconds 500
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 0 'Placement exits cleanly'
 $script:placed|ConvertTo-Json -Depth 4|Set-Content "$script:Repo\work\settlement-vr\placed.json"
 Send-Game @('save "FC_Settlement_Draft"')|Out-Null
 Start-Sleep -Seconds 1
}
Build-Plan 'aaaSettlementWaterWellING' 'aaaSettlementWaterWell' -54700 -77950
Build-Plan 'aaaSettlementShackAING' 'aaaSettlementShackA' -55200 -78100
Build-Plan 'aaaSettlementShackBING' 'aaaSettlementShackB' -55200 -77300
Build-Plan 'aaaWFPlanWorkbench' 'aaaWFWorkbench' -54500 -78200
Build-Plan 'aaaWFPlanClassicStreetDomeLampOn' 'aaaWFPropClassicStreetDomeLampOn' -54200 -78200
$placed|ConvertTo-Json -Depth 4|Set-Content "$script:Repo\work\settlement-vr\placed.json"
Send-Game @('aaaWFFortSuppliesRef.AddItem SpareParts 37','player.SetPos X -54051.7','player.SetPos Y -78599.8','player.SetAngle Z 325','save "FC_Settlement_Ready"')|Out-Null
Start-Sleep -Seconds 2
Save-Eyes 'settlement-outpost-built'
Write-Output 'PASS: Small settlement saved with original vehicle references'
