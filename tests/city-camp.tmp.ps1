. "$PSScriptRoot\casual-guide-helpers.ps1"
$ErrorActionPreference='Stop'
$script:Guide="$script:Repo\evidence\city-camp"
New-Item -ItemType Directory -Path $script:Guide -Force | Out-Null
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\FC QA City construction\NVSE\Plugins\FilthyCasualEnclave.dll'
$profileSaves='D:\TTWVR\MO2\profiles\FC QA City construction\saves'
function Tap-A {Send-XR 'btn a press 150';Start-Sleep -Milliseconds 480}
function Read-Probe {Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json}
function Terrain($x,$y){Get-Native "GetTerrainHeight $x $y"}
function Live-Plan([string]$plan,[string]$base,[string]$title,[int]$heading,[int]$reach,[int]$angle=0){
 $positions=@{'water tank'=@(-280,-255);'canvas shelter'=@(170,-180);'picnic table'=@(-150,-345);'footlocker'=@(70,-390)}
 $p=$positions[$title];$fromX=[int]($best.x+$p[0]);$fromY=[int]($best.y+$p[1]);$fromZ=(Terrain $fromX $fromY)+3
 Send-Game @("player.SetPos X $fromX","player.SetPos Y $fromY","player.SetPos Z $fromZ")|Out-Null
 if($plan -like 'FCCity*'){
   Send-Game "player.AddItem $plan 1"|Out-Null
   Get-Native 'Call (CompileScript "FilthyCasual/City/Inventory.txt") 1008'|Out-Null
 }
 if((Get-Native "player.GetItemCount $plan") -lt 1){Send-Game "player.AddItem $plan 1"|Out-Null}
 Send-Game @('set aaaWFBuildCat to 6',"player.SetAngle Z $heading")|Out-Null
 Assert-Equal (Get-Native 'Call aaaWFBuildCatFN 0') 1 "Native Fort Plans opens for $title"
 Start-Sleep -Milliseconds 600
 $target=Get-Native "ListGetFormIndex aaaWFFortPlanItems $plan"
 Assert-Equal ($target -ge 0) $true "$title is present in the Forts selector"
 for($j=0;$j -lt 3 -and (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') -ne $target;$j++){
   Send-XR 'stick r 0 -1';Start-Sleep -Milliseconds 240;Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 540
 }
 if((Get-Native 'aaaObjectPlaceingQuest.FormListIndex') -ne $target){
   Write-Output "Fixture selects $title through the native Forts NextObject path, selecting a known scene piece"
   Send-Game @("set aaaObjectPlaceingQuest.FormListIndex to $target",'set aaaObjectPlaceingQuest.NextObject to 1')|Out-Null
   Start-Sleep -Milliseconds 700
 }
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $target "$title selected by the native Forts quest"
 Send-XR @('grip r 1','hand r to grip .25 .89 -.34 -8 43 4 650','stick r 0 1')
 Start-Sleep -Milliseconds $reach
 Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 300
 foreach($pitch in 48,37,27,15,0,-15){
   if((Read-Probe).valid){break}
   Send-XR "hand r to grip .25 .89 -.34 -8 $pitch 4 250";Start-Sleep -Milliseconds 420
 }
 Send-XR 'grip r 0';Start-Sleep -Milliseconds 280
 $probe=Read-Probe
 Assert-Equal $probe.valid 1 "$title has a supported placement point"
 Write-Output ("BUILD TARGET $title "+($probe.point -join ','))
 if($angle){Send-Game "set aaaObjectPlaceingQuest.zapFaceing to $angle"|Out-Null}
 $before=Get-Native "player.GetItemCount $plan"
 if($script:record){Mark "Placing $title"}
 for($j=0;$j -lt 4;$j++){
   Tap-A
   Start-Sleep -Milliseconds 630
   if((Get-Native "player.GetItemCount $plan") -lt $before){break}
 }
 Start-Sleep -Milliseconds 900
 $after=Get-Native "player.GetItemCount $plan"
 Assert-Equal ($after -lt $before) $true "Forts consumed one $title blueprint through the normal confirmations"
 $hex=if($base -eq 'WaterWellRef'){'WaterWellRef'}else{
   $n=Get-Native "Call (CompileScript `"FCSettlementFind.txt`") $base"
   Assert-Equal ($n -ne 0) $true "$title is in the world" | Out-Host
   ('{0:X8}' -f ([long]$n -band 4294967295))
 }
 if($base -eq 'WaterWellRef'){Assert-Equal (Get-Native 'aaaSettlementMainLogic.SettlementStarted') 1 'Placing the water tank established the actual fort'}
 $sref=if($hex -eq 'WaterWellRef'){'WaterWellRef'}else{'(StringToRef "'+$hex+'")'}
 $xyz=@(0..2|ForEach-Object {Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$sref+' '+$_)})
 $script:built+=[pscustomobject]@{name=$title;id=$hex;stage=$base;xyz=$xyz}
 Send-XR 'btn b press 1700';Start-Sleep -Seconds 2
 for($j=0;$j -lt 4 -and (Get-Addon).menu;$j++){Tap-A}
 $script:built|ConvertTo-Json -Depth 3|Set-Content "$script:Guide\partial.json"
 Send-Game 'save "FC_CityCampProgress"'|Out-Null
 Start-Sleep -Seconds 1
}
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 140')
Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
for($j=0;$j -lt 6 -and (Get-Addon).menu;$j++){Tap-A}
Assert-Equal (Get-Native 'FCCityPlansEnabled') 1 'Ordinary Workshop-enabled boot exposes recipes'
Send-Game 'player.AddItem FCCityPlan139FC6 1'|Out-Null
Get-Native 'Call (CompileScript "FilthyCasual/City/Inventory.txt") 1008'|Out-Null
$vanilla=Get-Native 'ListGetFormIndex aaaWFAllPlans aaaSettlementWaterWellING'
Get-Native 'Call (CompileScript "FilthyCasual/City/Boot.txt") 0'|Out-Null
Assert-Equal (Get-Native 'FCCityPlansEnabled') 0 'City recipe gate closes'
Assert-Equal (Get-Native 'ListGetFormIndex aaaWFAllPlans FCCityPlan139FC6') -1 'Workshop off removes only the registered city blueprint'
Assert-Equal (Get-Native 'ListGetFormIndex aaaWFAllPlans aaaSettlementWaterWellING') $vanilla 'Original Forts plans retain their indices'
Get-Native 'Call (CompileScript "FilthyCasual/City/Boot.txt") 1'|Out-Null
Assert-Equal ((Get-Native 'ListGetFormIndex aaaWFAllPlans FCCityPlan139FC6') -ge 40) $true 'Restoring Workshop finds an already-owned blueprint'
Send-Game 'player.RemoveItem FCCityPlan139FC6 1 1'|Out-Null
Send-Game @('player.SetWeaponOut 0','set GameHour to 12','set aaaWFBuildGround to 1','aaaWFFortSuppliesRef.AddItem SpareParts 250','aaaWFFortSuppliesRef.AddItem TMMiscWood 200','aaaWFFortSuppliesRef.AddItem TMMiscCloth 100')|Out-Null
$originX=Get-Native 'player.GetPos X';$originY=Get-Native 'player.GetPos Y'
$best=$null
foreach($offset in @(@(1800,-2300),@(2500,-1500),@(-700,-2800),@(2500,1000),@(-1450,2250),@(1000,2400),@(-2200,-1400),@(1950,-3000),@(-2400,2000))){
 $x=[int]($originX+$offset[0]);$y=[int]($originY+$offset[1]);$z=Terrain $x $y
 $samples=@($z,(Terrain ($x+380) ($y+180)),(Terrain ($x-380) ($y+180)),(Terrain $x ($y-190)),(Terrain $x ($y+650)))
 $range=($samples|Measure-Object -Maximum -Minimum);$slope=$range.Maximum-$range.Minimum
 $ax=100000+$x;$ay=100000+$y
 $clear=Get-Native "Call (CompileScript `"FCQACityClearance.txt`") $ax $ay $z"
 $score=[math]::Sqrt($clear)-$slope*3
 if($null -eq $best -or $score -gt $best.score){$best=[pscustomobject]@{x=$x;y=$y;z=$z;slope=$slope;clear=[math]::Sqrt($clear);score=$score}}
}
Write-Output ("EMPTY SITE "+($best|ConvertTo-Json -Compress))
if(!$best -or $best.clear -lt 150){throw 'No clear patch available; refusing to place through existing scenery'}
$x=$best.x;$y=[int]($best.y-300);$z=(Terrain $x $y)+3
Send-Game @("player.SetPos X $x","player.SetPos Y $y","player.SetPos Z $z",'player.SetAngle Z 0')|Out-Null
Start-Sleep -Seconds 2
Send-XR @('hand l to grip -.22 .75 -.30 -8 50 -8 650','hand r to grip .25 .89 -.34 -8 45 4 750','head to 0 1.11 0 0 -4 0 650')
Start-Sleep -Seconds 1
Save-Eyes 'city-current-empty-field'|Out-Host
$script:built=@()
try{
 Start-Take 'build-a-fort' 160
 Mark 'Empty construction site'
 Live-Plan 'aaaSettlementWaterWellING' 'WaterWellRef' 'water tank' 312 1100
 Live-Plan 'FCCityPlan18AEC5' 'FCCityPiece18AEC5' 'canvas shelter' 30 1400
 Live-Plan 'FCCityPlan10EC4D' 'FCCityPiece10EC4D' 'picnic table' 355 770
 Live-Plan 'FCCityPlan139FC6' 'FCCityPiece139FC6' 'footlocker' 13 300
 $script:built | ConvertTo-Json -Depth 3|Set-Content "$script:Guide\placed.json"
 $viewX=[int]$best.x;$viewY=[int]($best.y-690);$viewZ=(Terrain $viewX $viewY)+3
 Send-Game @("player.SetPos X $viewX","player.SetPos Y $viewY","player.SetPos Z $viewZ",'player.SetAngle Z 0')|Out-Null
 Send-XR @('head to 0 1.2 0 0 -2 0 800','hand l to grip -.26 .69 -.26 0 40 0 1000','hand r to grip .26 .73 -.26 0 40 0 1000','stick l 0 -.72')
 Start-Sleep -Milliseconds 1700;Send-XR 'stick l 0 0'
 Start-Sleep -Milliseconds 700
 Save-Eyes 'city-current-fort'|Out-Host
 $company='(CompileScript "FilthyCasual/Forts/Company.txt")'
 Send-Game @('set aaaSettlementSuppliesStorageLogic.foodcount to 70','set aaaSettlementDaysCounter.guardcap to 20')|Out-Null
 foreach($who in @('KingsFaction','NCRFactionNV')){
  $idx=Get-Native "ListGetFormIndex FCCompanyDirectory $who"
  if($idx -ge 0){Send-Game "expr Call $company 4 $idx 0"|Out-Null;Start-Sleep -Milliseconds 950}
 }
 $hires=Get-Native 'aaaSettlementMapMarker.AuxVarSize "_FCCompanyGuards"'
 Write-Output "Native fort guards: $hires"
 Save-Eyes 'city-current-fort-company'|Out-Host
 Mark 'Finished outpost'
 Finish-Take
}finally{Stop-Take}
Send-Game 'save "FC_New_Goodsprings_Outpost"'|Out-Null
$deadline=[datetime]::UtcNow.AddSeconds(8)
do{Start-Sleep -Milliseconds 350;$files=@('fos','nvse'|ForEach-Object{Get-Item "$profileSaves\FC_New_Goodsprings_Outpost.$_" -ErrorAction SilentlyContinue}|Where-Object Length -gt 0)}until($files.Count -eq 2 -or [datetime]::UtcNow -gt $deadline)
Assert-Equal $files.Count 2 'Native fort save and NVSE co-save were written'
Send-Game 'load "FC_New_Goodsprings_Outpost"'|Out-Null
Start-Sleep -Seconds 6
Assert-Equal (Get-Native 'aaaSettlementMainLogic.SettlementStarted') 1 'Native settlement remains established after reload'
foreach($piece in $script:built|Where-Object id -ne 'WaterWellRef'){
 $n=Get-Native "Call (CompileScript `"FCSettlementFind.txt`") $($piece.stage)"
 Assert-Equal ('{0:X8}' -f ([long]$n -band 4294967295)) $piece.id "$($piece.name) is the same world reference after reload"
}
