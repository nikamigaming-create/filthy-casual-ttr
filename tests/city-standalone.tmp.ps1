. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide="$script:Repo\evidence\city-camp"
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\FC QA Workshop standalone\NVSE\Plugins\FilthyCasualEnclave.dll'
Send-XR @('capture off','pace free 60','input clear')
Send-Game 'load FC_New_Goodsprings_Outpost'|Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 5 -and (Get-Native 'GetActiveMenuMode') -eq 1001;$i++){Send-Game 'MenuTapKey 28'|Out-Null;Start-Sleep -Milliseconds 400}
if((Get-Native 'MenuMode') -ne 0){Send-Game 'CloseAllMenus'|Out-Null}
Assert-Equal (Get-Native 'IsModLoaded "EnclaveCommanderNV.esm"') 0 'Enclave Commander is absent from the test load order'
Assert-Equal (Get-Native 'IsModLoaded "Wasteland Forts.esm"') 1 'Wasteland Forts is installed'
Assert-Equal (Get-Native 'aaaSettlementMainLogic.SettlementStarted') 1 'Forts works without Enclave Commander'
$dir='aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards"'
$crew=@()
foreach($index in 0,1){
 $val=Get-Native "$dir $index"
 Assert-Equal ($val -ne 0) $true 'Saved resident exists'
 $crew+=('(StringToRef "{0:X8}")' -f ([long]$val -band 4294967295))
}
function Actor-Value($ref,$expr){Get-Native ('Call ({ref actor} => actor.'+$expr+') '+$ref)}
$x0=Actor-Value $crew[0] 'GetPos X';$y0=Actor-Value $crew[0] 'GetPos Y'
$x1=Actor-Value $crew[1] 'GetPos X';$y1=Actor-Value $crew[1] 'GetPos Y'
$x=[int](($x0+$x1)*.5);$y=[int](($y0+$y1)*.5-205);$z=(Get-Native "GetTerrainHeight $x $y")+3
Send-Game @("player.SetPos X $x","player.SetPos Y $y","player.SetPos Z $z",'player.SetAngle Z 0')|Out-Null
Send-XR @('head to 0 1.2 0 0 2 0 700','hand l to grip -.23 .67 -.22 0 24 0 700','hand r to grip .23 .67 -.22 0 24 0 700')
Start-Sleep -Seconds 1
Save-Eyes 'city-neutral-residents'|Out-Host
$obs=@()
for($k=0;$k -lt 5;$k++){
 $o=[ordered]@{time=[datetime]::UtcNow.ToString('o')}
 foreach($i in 0,1){
  $o["actor$i"]=$crew[$i]
  foreach($cmd in 'IsInCombat','GetCombatTarget','GetAV Health','GetDead'){$o["$i $cmd"]=Actor-Value $crew[$i] $cmd}
 }
 $obs+=[pscustomobject]$o
 Start-Sleep -Milliseconds 550
}
$obs|ConvertTo-Json|Set-Content "$script:Guide\neutral-residents.json"
Write-Output ($obs|ConvertTo-Json -Compress)
Send-Game @('player.AddItem FCCityPlan139FC6 1','player.SetWeaponOut 0','set aaaWFBuildCat to 6')|Out-Null
Get-Native 'Call (CompileScript "FilthyCasual/City/Inventory.txt") 1008'|Out-Null
Assert-Equal (Get-Native 'Call aaaWFBuildCatFN 0') 1 'Standalone Workshop starts through ordinary Fort Plans'
Start-Sleep -Milliseconds 500
Send-XR @('grip r 1','hand r to grip .19 .93 -.34 -10 42 5 650','stick r 0 1')
Start-Sleep -Milliseconds 1100
Send-XR @('stick r 0 0','grip r 0')
Start-Sleep -Milliseconds 400
$state=Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json
Assert-Equal ($state.distance -gt 270) $true 'Right-hand grip changes real preview distance with the command mod absent'
Assert-Equal $state.valid 1 'Standalone probe finds walkable support'
Assert-Equal ($null -ne $state.renderedBeamAxis -and $state.muzzleGap -lt .15) $true 'Standalone probe is visible and its beam stays on the muzzle'
Send-XR 'btn b press 1600'
Start-Sleep -Seconds 2
# Native recruitment changes only this discarded session. Start filming before admission.
try{
 Start-Take 'faction-observation' 34
 Mark 'NCR and Kings before allowing rivals'
 Start-Sleep -Seconds 3
 $company='(CompileScript "FilthyCasual/Forts/Company.txt")'
 $slot=Get-Native 'ListGetFormIndex FCCompanyDirectory VCaesarsLegionFaction'
 Assert-Equal (Get-Native "Call $company 6 0 0") 1 'Allow existing rivals at this unsaved fort'
 Send-Game "expr Call $company 4 $slot 0"|Out-Null
 Mark 'Legion admitted'
 Start-Sleep -Seconds 8
 Save-Eyes 'city-rival-observation'|Out-Host
 Finish-Take
}finally{Stop-Take}
