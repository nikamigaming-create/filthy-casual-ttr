. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide="$script:Repo\outputs\field-kit";New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Enclave - Development\NVSE\Plugins\FilthyCasualEnclave.dll'
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_RobCo_FieldKit_Test')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 10;$i++){if((Get-Addon).menu){Send-XR @('btn a press 140')};Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 16','player.AddItem aaaSettlementGuardTowerING 1','player.AddItem aaaSettlementBarracksING 1','player.AddItem aaaSettlementMarketING 1','player.AddItem SpareParts 1000','player.AddItem TMMiscWood 1000','player.AddItem aaaWFStone 1000','player.AddItem TMMiscCloth 1000','player.AddItem TMMiscGlass 1000','player.AddItem ScrapElectronics 1000','set aaaWFBuildGround to 1','set aaaWFBuildCat to 6')|Out-Null
Send-Game @('ResetQuest J3XRadioMenu','StartQuest J3XRadioMenu')|Out-Null
Start-Sleep -Seconds 2
Send-XR @('btn b press 180');Start-Sleep -Seconds 1
Send-XR @('hand l to grip -.12 1.0 -.4 -8 50 -8 1200','hand r to grip .22 .92 -.12 5 55 5 1200','head to 0 1.1 0 0 -15 0 1200');Start-Sleep -Seconds 2
$placed=@()
function Snapshot {Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json}
function Point-Screen([double]$u,[double]$v){
 for($j=0;$j -lt 4;$j++){
  $pose=python "$PSScriptRoot\field-probe-aim.py" $u $v|ConvertFrom-Json;if(!$pose){throw 'Screen aim failed'}
  Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F4} {4:F4} {5:F4} 500" -f $pose.position[0],$pose.position[1],$pose.position[2],$pose.angles[0],$pose.angles[1],$pose.angles[2]));Start-Sleep -Milliseconds 700
 }
}
function Click-Probe {Send-XR @('trigger r 1');Start-Sleep -Milliseconds 180;Send-XR @('trigger r 0');Start-Sleep -Milliseconds 900}
function Raise-Device {
 Send-XR @('hand l to grip -.12 1.0 -.4 -8 50 -8 1100','hand r to grip .22 .92 -.12 5 55 5 1100','head to 0 1.1 0 0 -15 0 1100');Start-Sleep -Milliseconds 1250
}
function Lower-Device {
 Send-XR @('hand l to grip -.28 .72 -.28 -8 50 -8 1300','hand r to grip .2 .8 -.3 5 48 5 1300','head to 0 1.1 0 0 -3 0 1300');Start-Sleep -Milliseconds 1500
}
function Build-One([string]$plan,[string]$base,[double]$yaw){
 $target=Get-Native ("ListGetFormIndex aaaWFFortPlanItems $plan")
 for($i=0;$i -lt 30;$i++){if((Get-Native 'aaaObjectPlaceingQuest.FormListIndex') -eq $target){break};Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 130;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 330}
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $target ('Selected '+$plan)
 Raise-Device;Start-Sleep -Seconds 1
 Mark ('Position '+$base)
 Lower-Device
 Send-XR @('grip r 1',("hand r to grip .2 .85 -.35 {0} 48 5 1600" -f $yaw),'stick r 0 .8');Start-Sleep -Milliseconds 1600;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 300;Send-XR @('grip r 0');Start-Sleep -Seconds 2
 Assert-Equal (Snapshot).valid 1 'Native build surface valid'
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $target 'Grip and range keep the selected plan'
 Assert-Equal (Get-Native 'GetUIFloat "HUDMainMenu/WFBuild/_on"') 0 'No floating builder HUD after changing plans'
 Save-Eyes $base|Out-Host
 Send-XR @('btn a press 180');Start-Sleep -Milliseconds 1200
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 5 'Original build confirmation'
 Raise-Device;Start-Sleep -Seconds 1
 Send-XR @('btn a press 180');Start-Sleep -Seconds 2
 $ref=Get-Native ('Call (CompileScript "FCSettlementFind.txt") '+$base)
 Assert-Equal ($ref -ne 0) $true ('Native construction completed: '+$base)
 $hex=('{0:X8}' -f ([long]$ref -band 4294967295));$script:placed+=@{base=$base;ref=$hex}
 Lower-Device;Start-Sleep -Seconds 2
}
try {
 Start-Take 'robco-base-command-final' 175
 Mark 'One physical terminal for both modes'
 Point-Screen .50 1.268
 Assert-Equal (Snapshot).hovered 1 'Physical Workshop switch'
 Click-Probe;Start-Sleep -Seconds 2
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 2 'Physical switch enters original builder'
 Build-One 'aaaSettlementGuardTowerING' 'aaaSettlementGuardTower' -35
 Build-One 'aaaSettlementBarracksING' 'aaaSettlementBarracks' 12
 Build-One 'aaaSettlementMarketING' 'aaaSettlementMarket' 55
 Raise-Device;Point-Screen .82 1.268;Assert-Equal (Snapshot).hovered 2 'Physical Command switch'
 Click-Probe;Start-Sleep -Seconds 2
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 0 'Mode switch closes native builder'
 Mark 'Command mode using the physical switch'
 Point-Screen .2 .77;Assert-Equal (Snapshot).hovered 4 'Radio on device';Click-Probe
 Point-Screen .4 .39;Click-Probe
 Point-Screen .20 .39;Assert-Equal (Snapshot).hovered 201 'Follow order selected';Click-Probe
 Assert-Equal (Get-Native 'J3XAlphaSquadGlobalCommand') 0 'Original Alpha squad follows'
 Mark 'Original troops follow the player'
 Lower-Device;Send-XR @('stick l 0 -.65');Start-Sleep -Seconds 4;Send-XR @('stick l 0 0');Start-Sleep -Seconds 3
 Raise-Device;Point-Screen .2 .77;Click-Probe;Point-Screen .4 .39;Click-Probe;Point-Screen .20 .48;Click-Probe
 Assert-Equal (Get-Native 'J3XAlphaSquadGlobalCommand') 1 'Original Alpha squad guards'
 Mark 'Guard the newly constructed base'
 Lower-Device;Start-Sleep -Seconds 3
 Save-Eyes 'field-fort-guarded'|Out-Host
 Send-XR @('btn b press 180');Start-Sleep -Seconds 1
 Send-Game @('save "FC_RobCo_Fort_Showcase"')|Out-Null;Start-Sleep -Seconds 2
 $placed|ConvertTo-Json|Set-Content "$script:Guide\fort-built.json"
 Finish-Take
 Send-Game @('load FC_RobCo_Fort_Showcase')|Out-Null;Start-Sleep -Seconds 7
 Assert-Equal (Get-Native 'J3XAlphaSquadGlobalCommand') 1 'Guard order survives reload'
 foreach($item in $placed){Assert-Equal (Get-Native ('IsFormValid (StringToRef "'+$item.ref+'")')) 1 ('Saved '+$item.base)}
 Write-Output 'PASS: physical mode switches, constructed fort, follow/guard and persistence'
} finally {Stop-Take}
