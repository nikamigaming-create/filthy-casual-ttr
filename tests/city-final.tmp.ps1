. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide="$script:Repo\evidence\city-camp"
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\FC QA City construction\NVSE\Plugins\FilthyCasualEnclave.dll'
$savedir='D:\TTWVR\MO2\profiles\FC QA City construction\saves'
$name='FC_New_Goodsprings_Outpost'
Send-XR @('capture off','pace free 60','input clear')
Send-Game "load $name"|Out-Null
Start-Sleep -Seconds 6
if((Get-Native 'MenuMode') -ne 0){Send-Game 'CloseAllMenus'|Out-Null;Start-Sleep -Milliseconds 600}
Assert-Equal (Get-Native 'aaaSettlementMainLogic.SettlementStarted') 1 'Saved outdoor fort is established'
$fn='(CompileScript "FilthyCasual/Forts/Company.txt")'
$browse='(CompileScript "FilthyCasual/City/Browse.txt")'
Assert-Equal ((Get-Native $browse) -ne 0) $true 'Current native blueprint browse script compiles'
try{
Assert-Equal ((Get-Native $fn) -ne 0) $true 'Current native Company script compiles in the fort profile'
$fort=$(Get-Native 'aaaSettlementMapMarker.GetDistance WaterWellRef')
Write-Output "Map marker is $fort units from the placed water tank."
Send-Game @('set aaaSettlementSuppliesStorageLogic.foodcount to 70','set aaaSettlementDaysCounter.guardcap to 20','set Gamehour to 11','player.SetWeaponOut 0')|Out-Null
foreach($tag in @('NCRFactionNV','KingsFaction')){
 $index=Get-Native "ListGetFormIndex FCCompanyDirectory $tag"
 Assert-Equal ($index -ge 0) $true "$tag is available"
 Send-Game "expr Call $fn 4 $index 0"|Out-Host
 Start-Sleep -Milliseconds 600
}
$roster='aaaSettlementMapMarker.AuxVarSize "_FCCompanyGuards"'
Assert-Equal (Get-Native $roster) 2 'NCR and the Kings both deployed at the established fort'
$guard=Get-Native 'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 0'
# Move the test player to the west approach to frame the fort and its residents.
$px=-66925;$py=4660;$pz=(Get-Native "GetTerrainHeight $px $py")+3
Send-Game @("player.SetPos X $px","player.SetPos Y $py","player.SetPos Z $pz",'player.SetAngle Z 0')|Out-Null
Send-XR @('head to 0 1.55 0 8 -4 0 650','hand l to grip -.22 .75 -.3 0 32 8 550','hand r to grip .22 .74 -.3 0 32 -8 550')
Start-Sleep -Seconds 1
Save-Eyes 'city-final-fort-crew'|Out-Host
$before=(Get-Item "$savedir\$name.fos").LastWriteTimeUtc
Send-Game "save $name"|Out-Null
$until=[datetime]::UtcNow.AddSeconds(10)
do{Start-Sleep -Milliseconds 400;$files=@('fos','nvse'|ForEach-Object{Get-Item "$savedir\$name.$_" -ErrorAction SilentlyContinue}|Where-Object {$_.Length -gt 0 -and $_.LastWriteTimeUtc -gt $before})}until($files.Count -eq 2 -or [datetime]::UtcNow -gt $until)
Assert-Equal $files.Count 2 'Current save and companion co-save reached disk'
Send-Game "load $name"|Out-Null
Start-Sleep -Seconds 5
Assert-Equal (Get-Native $roster) 2 'Both residents survive loading'
Assert-Equal (Get-Native 'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 0') $guard 'Same deployed guard survives loading'
$pieces=Get-Content "$script:Guide\placed.json" -Raw|ConvertFrom-Json
foreach($p in $pieces|Where-Object id -ne 'WaterWellRef'){
 $id=Get-Native "Call (CompileScript `"FCSettlementFind.txt`") $($p.stage)"
 Assert-Equal ('{0:X8}' -f ([long]$id -band 4294967295)) $p.id "$($p.name) remains in the same fort save"
}
}catch{$crewFailure=$_;Write-Output "Crew check failed independently: $_"}
Send-Game @('player.AddItem FCCityPlan139FC6 1','player.AddItem FCCityPlan18AEC5 1','set aaaWFBuildCat to 6')|Out-Null
Get-Native 'Call (CompileScript "FilthyCasual/City/Inventory.txt") 1008'|Out-Null
Assert-Equal (Get-Native 'Call aaaWFBuildCatFN 0') 1 'Stock builder opens Fort Plans'
Start-Sleep -Seconds 1
$index=Get-Native 'aaaObjectPlaceingQuest.FormListIndex'
$baselineDraw=Join-Path $script:Session 'enclave-state.json'
$rays=[Collections.Generic.List[object]]::new()
function Capture-Bore([int]$n){
 for($k=0;$k -lt $n;$k++){
  Start-Sleep -Milliseconds 130
  $p=Get-Content $baselineDraw -Raw|ConvertFrom-Json
  if(!$p.renderedBarrelAxis -or !$p.renderedBeamAxis){continue}
  $barrel=$p.renderedBarrelAxis;$beam=$p.renderedBeamAxis
  $err=[math]::Sqrt([math]::Pow(($barrel[0]-$beam[0]),2)+[math]::Pow(($barrel[1]-$beam[1]),2)+[math]::Pow(($barrel[2]-$beam[2]),2))
  $rays.Add([pscustomobject]@{delta=$err;gap=$p.muzzleGap;axis=$barrel;held=$p.held;point=$p.point})
 }
}
try{
 Start-Take 'barrel-and-crew' 38
 Mark 'Grip and sweep the pointer over the campsite'
 Send-XR @('head to 0 1.28 0 3 -14 0 600','hand l to grip -.22 .82 -.30 -8 44 -6 700','hand r to grip .21 .99 -.40 -18 43 4 700','grip r 1')
 Capture-Bore 10
 Mark 'Hold gun still, extend placement distance'
 Send-XR 'stick r 0 1'
 Capture-Bore 8
 Send-XR 'stick r 0 0'
 Send-XR 'hand r to grip .24 .99 -.37 26 54 8 1000'
 Capture-Bore 12
 Send-XR 'grip r 0'
 Mark 'Preview parked, probe still follows the right hand'
 Send-XR 'hand r to grip .23 .98 -.40 -24 38 2 950'
 Capture-Bore 12
 Send-XR 'hand r to grip .21 .99 -.40 8 42 8 750'
 Capture-Bore 10
 Save-Eyes 'city-final-barrel-sweep'|Out-Host
 Finish-Take
}finally{Stop-Take}
$rays|ConvertTo-Json -Depth 4|Set-Content "$script:Guide\barrel-and-crew-geometry.json"
Assert-Equal ($rays.Count -gt 30) $true 'Sampled actual visible beam and muzzle transforms during the sweep'
Assert-Equal (($rays.delta|Measure-Object -Maximum).Maximum -lt .003) $true 'Rendered beam stays within 0.18 degrees of stock muzzle throughout'
Assert-Equal (($rays.gap|Measure-Object -Maximum).Maximum -lt .15) $true 'Rendered beam remains attached at the native muzzle throughout'
Assert-Equal (($rays|Where-Object held).Count -gt 0 -and ($rays|Where-Object {!$_.held}).Count -gt 0) $true 'Both repositioning and frozen placement sampled'
$first=$rays[0].axis
$swing=($rays|ForEach-Object {[math]::Sqrt([math]::Pow($_.axis[0]-$first[0],2)+[math]::Pow($_.axis[1]-$first[1],2)+[math]::Pow($_.axis[2]-$first[2],2))}|Measure-Object -Maximum).Maximum
Assert-Equal ($swing -gt .2) $true 'Sample includes at least eleven degrees of barrel motion'
Write-Output "Recorded barrel sweep samples: $($rays.Count), maximum unit-axis difference $(($rays.delta|Measure-Object -Maximum).Maximum), maximum gap $(($rays.gap|Measure-Object -Maximum).Maximum)."
Send-XR @('grip r 0','stick r 0 -1')
Start-Sleep -Milliseconds 650
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') ($index+1) 'One thumbstick hold advances exactly one real 3D plan'
Start-Sleep -Milliseconds 350
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') ($index+1) 'Held stick leaves selected model stable'
Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 500
Send-XR 'stick r 0 1';Start-Sleep -Milliseconds 600
Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $index 'Opposite deflection restores the previous plan'
Send-XR @('stick r 0 0','btn b press 1700')
Start-Sleep -Seconds 2
if(!$crewFailure){
 Send-Game "load $name"|Out-Null;Start-Sleep -Seconds 5
 $ncrId=Get-Native 'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 0'
 $ncr=('(StringToRef "{0:X8}")' -f ([long]$ncrId -band 4294967295))
 $legion=Get-Native 'ListGetFormIndex FCCompanyDirectory VCaesarsLegionFaction'
 Assert-Equal (Get-Native "Call $fn 6 0 0") 1 'Enabled rivals on the disposable observation only'
 Send-Game "expr Call $fn 4 $legion 0"|Out-Null
 Assert-Equal (Get-Native $roster) 3 'Legion guard joins the disposable scene'
 $legionId=Get-Native 'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 2'
 $legref= ('(StringToRef "{0:X8}")' -f ([long]$legionId -band 4294967295))
 $observations=@()
 foreach($second in 0..4){
  $row=[ordered]@{tick=$second}
  foreach($tag in @('ncr','legion')){
   $who=if($tag -eq 'ncr'){$ncr}else{$legref}
   foreach($cmd in 'IsInCombat','GetCombatTarget','GetAV Health','GetDead'){
    $row["$tag $cmd"]=Get-Native ('Call ({ref actor} => actor.'+$cmd+') '+$who)
   }
  }
  $observations+=[pscustomobject]$row;Start-Sleep -Seconds 1
 }
 Write-Output ($observations|ConvertTo-Json -Compress)
 $observations|ConvertTo-Json|Set-Content "$script:Guide\unforced-rivals.json"
}
if($crewFailure){throw $crewFailure}
