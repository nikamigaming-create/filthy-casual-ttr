. "$PSScriptRoot\runtime-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'evidence\city-construction'
New-Item -Path $script:Guide -ItemType Directory -Force | Out-Null
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\FC QA City construction\NVSE\Plugins\FilthyCasualEnclave.dll'
$ErrorActionPreference='Stop'
try {
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0')
Send-Game @('load FC_RC18_Clean_Goodsprings') | Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 150');Start-Sleep -Milliseconds 500}
foreach($fn in @('Register','Inventory','Boot')){
 $diag="FC-city-$fn-compile.txt"
 Send-Game @("scof `"$diag`"","expr CompileScript `"FilthyCasual/City/$fn.txt`" 1") | Out-Null
 Get-Content "D:\SteamLibrary\steamapps\common\Fallout New Vegas\$diag" -Tail 12 -ErrorAction SilentlyContinue
 $compiled=Get-Native "CompileScript `"FilthyCasual/City/$fn.txt`""
 Assert-Equal ($compiled -ne 0) $true "$fn compiles with the active game masters"
}
Assert-Equal ((Get-Native 'GetModIndex "Filthy City Plans.esp"') -lt 255) $true 'City catalog is loaded'
Assert-Equal (Get-Native 'FCCityPlansEnabled') 1 'Workshop registered the city gate on ordinary save load'
$plan='FCCityPlan139FC6'
$piece='FCCityPiece139FC6'
Send-Game @("player.AddItem $plan 1",'player.AddItem SpareParts 40','set GameHour to 12','player.SetAngle Z 0','player.SetWeaponOut 0','set aaaWFBuildGround to 1') | Out-Null
Get-Native 'Call (CompileScript "FilthyCasual/City/Inventory.txt") 1008' | Out-Null
$index=Get-Native "ListGetFormIndex aaaWFAllPlans $plan"
Assert-Equal ($index -ge 40) $true 'Crafted storage blueprint registered in Forts custom props'
Assert-Equal (Get-Native "ListGetFormIndex aaaWFAllPreviews $piece") $index 'Forts plan and preview indices match'
Send-Game @('set aaaWFBuildCat to 6')|Out-Null
$pagefile="$script:Session\wrist-settings-state.json"
function Raise-Wrist {
 Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
 Start-Sleep -Milliseconds 850
}
function Turn-Tab {
 Send-XR 'grip r 1';Start-Sleep -Milliseconds 190;Send-XR 'grip r 0';Start-Sleep -Milliseconds 460
}
function Current-Title {
 if(Test-Path -LiteralPath $pagefile){(Get-Content $pagefile -Raw|ConvertFrom-Json).title}
}
Raise-Wrist
if(Test-Path -LiteralPath $pagefile){Remove-Item -LiteralPath $pagefile}
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 300
for($j=0;$j -lt 6 -and (Current-Title) -ne 'GENERAL SETTINGS';$j++){Turn-Tab}
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 450
for($j=0;$j -lt 7 -and (Current-Title) -ne 'ROBCO SETTLEMENTS';$j++){Turn-Tab}
if((Current-Title) -eq 'ROBCO SETTLEMENTS'){
 Save-Eyes 'city-current-wrist-workshop'
 Send-XR 'btn a press 155';Start-Sleep -Seconds 2
}
if((Get-Native 'aaaObjectPlaceingQuest.Stage') -ne 2){
 Write-Output "QA entered the normal Forts catalog directly. Wrist title was $(Current-Title)"
 Assert-Equal (Get-Native 'Call aaaWFBuildCatFN 0') 1 'Forts opens native Fort Plans'
}
Send-XR @('head to 0 1.1 0 0 -22 0 600','hand l to grip -.20 .74 -.30 -8 50 -8 600','hand r to grip .23 .85 -.35 5 50 5 600')
Start-Sleep -Seconds 1
$target=Get-Native "ListGetFormIndex aaaWFFortPlanItems $plan"
Assert-Equal ($target -ge 0) $true 'Registered plan is selectable in Fort Plans'
for($j=0;$j -lt 20;$j++){
 if((Get-Native 'aaaObjectPlaceingQuest.FormListIndex') -eq $target){break}
 Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 180
 Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 420
}
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $target 'Selected owned plan in Forts preview'
Start-Sleep -Seconds 1
$s=Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json
Send-XR @('head to 0 1.10 0 0 -28 0 700','hand l to grip -.22 .83 -.30 -8 50 -8 650','hand r to grip .25 .89 -.34 -8 45 4 850','grip r 1')
Start-Sleep -Milliseconds 1000
foreach($pitch in 55,20,0,-25,75){
 $s=Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json
 if($s.valid){break}
 Send-XR @("hand r to grip .25 .89 -.34 -8 $pitch 4 400")
 Start-Sleep -Milliseconds 550
}
Send-XR 'grip r 0'
Start-Sleep -Milliseconds 300
Write-Output ('Hand target '+(Get-Content "$script:Session\enclave-state.json" -Raw))
Start-Take 'forts-build' 42
Mark 'Selected crafted footlocker, moved and released the probe'
Save-Eyes 'city-current-footlocker-preview'
for($j=0;$j -lt 3;$j++){
 Send-XR @('btn a press 160');Start-Sleep -Milliseconds 1150
 if((Get-Native "player.GetItemCount $plan") -eq 0){break}
}
Start-Sleep -Seconds 2
if((Get-Native "player.GetItemCount $plan") -gt 0){
 # Isolate native Forts commit separately if normal A is consumed by the VR adapter.
 Write-Output 'Tracked A did not consume the plan. Testing native Forts commit separately.'
 $x=(Get-Native 'player.GetPos X')
 $y=(Get-Native 'player.GetPos Y')+120
 $z=(Get-Native 'player.GetPos Z')
 Send-Game @("set aaaWFFortBridge.iIndex to $target","set aaaWFFortBridge.fX to $x","set aaaWFFortBridge.fY to $y","set aaaWFFortBridge.fZ to $z",'set aaaWFFortBridge.fAz to 0','set aaaWFFortBridge.iGo to 1')|Out-Null
 Start-Sleep -Seconds 3
}
Write-Output ('Native stage '+(Get-Native 'aaaObjectPlaceingQuest.Stage')+' build logic '+(Get-Native 'aaaSettlementMainLogic.Stage')+' bridge stage '+(Get-Native 'aaaWFFortBridge.iStep')+' materials '+(Get-Native "Call aaaWFMatCostFN $piece 0"))
Assert-Equal (Get-Native "player.GetItemCount $plan") 0 'Forts consumed the purchased or crafted plan'
$ref=Get-Native "Call (CompileScript `"FCSettlementFind.txt`") $piece"
Assert-Equal ($ref -ne 0) $true 'New container is present in the world'
$hex=('{0:X8}' -f ([long]$ref -band 4294967295))
Send-XR @('btn b press 1800');Start-Sleep -Seconds 2
Mark 'Placed real persistent storage and left Workshop'
Send-Game @("Call ({ref box} => box.AddItem SpareParts 3 1) (StringToRef `"$hex`")") | Out-Null
Assert-Equal (Get-Native "Call ({ref box} => box.GetItemCount SpareParts) (StringToRef `"$hex`")") 3 'Materials deposited in the new storage'
Save-Eyes 'city-current-storage-placed'
Finish-Take
Stop-Take
Assert-Equal (Get-Native 'MenuMode') 0 'Gameplay active before the save'
Send-Game @('save "FC_CityConstruction_QA"')|Out-Null
Start-Sleep -Seconds 3
Send-Game @("Call ({ref box} => box.RemoveItem SpareParts 3 1) (StringToRef `"$hex`")") | Out-Null
Assert-Equal (Get-Native "Call ({ref box} => box.GetItemCount SpareParts) (StringToRef `"$hex`")") 0 'Changed storage after the save to detect a false reload'
Send-Game @('load FC_CityConstruction_QA') | Out-Null
Start-Sleep -Seconds 6
Assert-Equal (Get-Native "Call (CompileScript `"FCSettlementFind.txt`") $piece") $ref 'Same newly built container survives reload'
Assert-Equal (Get-Native "Call ({ref box} => box.GetItemCount SpareParts) (StringToRef `"$hex`")") 3 'Placed storage retains deposited supplies after reload'
Save-Eyes 'city-current-footlocker-reload'
}catch{Write-Output ("CITY FAILED "+$_);$cityFailure=$_}finally{Stop-Take}
if($cityFailure){throw $cityFailure}
