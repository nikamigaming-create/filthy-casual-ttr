. "$PSScriptRoot\runtime-helpers.ps1"
$fn='(CompileScript "FilthyCasual/Forts/Company.txt")'
function Read-Company([int]$op,[int]$first=0,[int]$second=0){
    Get-Native "Call $fn $op $first $second"
}
function Invoke-Hire([int]$index){
    Send-Game @("expr Call $fn 4 $index 0") | Out-String | Write-Output
}
function Get-Index([string]$edid){
    Get-Native "ListGetFormIndex FCCompanyDirectory $edid"
}
Send-XR @('capture off','pace free 60','input clear')
Send-Game @('load FC_RC18_Clean_Goodsprings') | Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 12 -and (Get-Native 'GetActiveMenuMode') -eq 1001;$i++){
    Send-Game 'MenuTapKey 28' | Out-Null
    Start-Sleep -Milliseconds 450
}
if((Get-Native 'MenuMode') -ne 0){Send-Game 'CloseAllMenus'|Out-Null;Start-Sleep -Milliseconds 600}
Assert-Equal (Get-Native 'MenuMode') 0 'Goodsprings fixture has entered gameplay'
$installed=Get-Native 'GetModIndex "Filthy Casual Faction Company.esp"'
Assert-Equal ($installed -lt 255) $true 'Faction catalog loaded in MO2'
Assert-Equal ((Get-Native $fn) -ne 0) $true 'Faction policy compiles against loaded masters'
$ncr=Get-Index 'NCRFactionNV'
$legion=Get-Index 'VCaesarsLegionFaction'
Assert-Equal ($ncr -ge 0 -and $legion -ge 0) $true 'Directory contains NCR and Legion'
Assert-Equal ((Read-Company 0) -gt 100) $true 'Directory enumerates the installed load order'
Assert-Equal (Read-Company 5) 0 'Rivals separated by default'
$reaction=Read-Company 7 $ncr $legion
Assert-Equal (([int][math]::Floor($reaction/4) -eq 1) -or ($reaction%4 -eq 1)) $true 'Game reports NCR and Legion are enemies'
Send-Game @('set aaaSettlementMainLogic.SettlementStarted to 1','set aaaSettlementSuppliesStorageLogic.foodcount to 70','set aaaSettlementDaysCounter.guardcap to 20','set aaaSettlementDaysCounter.guardcount to 0','aaaSettlementMapMarker.MoveTo player')|Out-Null
Invoke-Hire $ncr
$first=Get-Native 'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 0'
Assert-Equal ($first -ne 0) $true 'First native Forts recruit spawned'
Assert-Equal (Get-Native 'aaaSettlementSuppliesStorageLogic.foodcount') 60 'Hire takes exactly ten food'
Invoke-Hire $ncr
if($privateQA){
    Assert-Equal (Get-Native 'aaaSettlementSuppliesStorageLogic.foodcount') 50 'Second same-faction guard costs ten food'
    $second=Get-Native 'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 1'
    Assert-Equal ($second -ne 0 -and $second -ne $first) $true 'Second guard is a distinct actor'
}
Invoke-Hire $legion
$remaining=if($privateQA){50}else{60}
Assert-Equal (Get-Native 'aaaSettlementSuppliesStorageLogic.foodcount') $remaining 'Blocked enemy costs nothing'
$neutralSlot=$null
foreach($name in 'KingsFaction','RegulatorFaction','ReillysRangersFaction','Vault101TunnelSnakesFaction'){
    $index=Get-Index $name
    if($index -ge 0 -and (Read-Company 7 $ncr $index) -eq 0){$neutralSlot=$index;break}
}
Assert-Equal ($null -ne $neutralSlot) $true 'Found two mutually neutral factions in the game'
Invoke-Hire $neutralSlot
Assert-Equal (Get-Native 'aaaSettlementSuppliesStorageLogic.foodcount') ($remaining-10) 'Neutral hire admitted in default mode'
Assert-Equal (Read-Company 7 $ncr $neutralSlot) 0 'Hiring keeps both directions neutral'
Assert-Equal (Read-Company 6) 1 'Rivals allowed on this fort'
Invoke-Hire $legion
Assert-Equal (Get-Native 'aaaSettlementMapMarker.AuxVarSize "_FCCompanyGuards"') ((70-$remaining)/10+2) 'Both enemy origins can be stationed with the neutral'
Assert-Equal (Get-Native 'aaaSettlementSuppliesStorageLogic.foodcount') ($remaining-20) 'Each hire takes ten food'
$profileRoot=if($env:FC_QA_PROFILE_SAVES){$env:FC_QA_PROFILE_SAVES}else{'D:\TTWVR\MO2\profiles\FC QA Pool controls\saves'}
$saveName='FC_QA_Company_'+[datetime]::UtcNow.ToString('yyyyMMdd_HHmmss')
if($privateQA){$saveName='FC_CompanyGate'}
Send-Game @('coc GSProspectorSaloonInterior')|Out-Null
Start-Sleep -Seconds 6
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Milliseconds 600
Assert-Equal (Get-Native 'player.GetInCell GSProspectorSaloonInterior') 1 'Player reached the safe interior before saving'
Assert-Equal (Get-Native 'player.GetDead') 0 'Player is alive'
Assert-Equal (Get-Native 'player.IsInCombat') 0 'Player can save out of combat'
Assert-Equal (Get-Native 'MenuMode') 0 'Gameplay can accept a normal save'
Send-Game ('save "'+$saveName+'"')|Out-Null
$ends=[datetime]::UtcNow.AddSeconds(10)
do {
    Start-Sleep -Milliseconds 250
    $written=@('fos','nvse' | ForEach-Object {Get-Item -LiteralPath "$profileRoot\$saveName.$_" -ErrorAction SilentlyContinue} | Where-Object Length -gt 0)
}until($written.Count -eq 2 -or [datetime]::UtcNow -ge $ends)
Assert-Equal $written.Count 2 'Both the game save and NVSE co-save exist in this private profile'
Assert-Equal (Read-Company 6) 0 'Change policy after saving to distinguish a real reload'
Send-Game ('load "'+$saveName+'"')|Out-Null
Start-Sleep -Seconds 5
Assert-Equal (Read-Company 5) 1 'Fort policy survives save and reload'
Assert-Equal (Get-Native 'aaaSettlementMapMarker.AuxVarGetRef "_FCCompanyGuards" 0') $first 'Same recruited actor survives reload'
Assert-Equal (Read-Company 7 $ncr $legion) $reaction 'Recruitment preserves both faction reactions'
