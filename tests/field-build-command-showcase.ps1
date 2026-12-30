. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide="$script:Repo\outputs\field-kit";New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Enclave - Development\NVSE\Plugins\FilthyCasualEnclave.dll'
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -10 0','btn a press 180')
Send-Game @('load FC_Settlement_Ready')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 10;$i++){if((Get-Addon).menu){Send-XR @('btn a press 140')};Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 10','player.SetPos X -54000','player.SetPos Y -78900','player.AddItem aaaWFPlanJunkWall1 1','player.AddItem SpareParts 800','player.AddItem TMMiscWood 800','player.AddItem ScrapMetal 800','set aaaWFBuildGround to 1','set aaaWFBuildCat to 6','set J3XVertibirdAIQuest.iActiveSquad to 1')|Out-Null
$troops=@()
for($i=0;$i -lt 3;$i++){
 $ref=Get-Native 'player.PlaceAtMe (GetFormFromMod "EnclaveCommanderNV.esm" "034EBA") 1'
 Assert-Equal ($ref -ne 0) $true 'Original NCR squad member exists'
 $hex=('{0:X8}' -f ([long]$ref -band 4294967295));$troops+=$hex
 $x=$i*110;$y=250;$z=0
 Get-Native ('Call (CompileScript "FCFieldFixture.txt") (StringToRef "'+$hex+'") '+$x+' '+$y+' '+$z)|Out-Null
}
Start-Sleep -Seconds 3
function Snapshot {Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json}
function Point-Screen([double]$u,[double]$v){
 for($j=0;$j -lt 4;$j++){
  $pose=python "$PSScriptRoot\field-probe-aim.py" $u $v|ConvertFrom-Json;if(!$pose){throw 'Screen aim failed'}
  Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F4} {4:F4} {5:F4} 500" -f $pose.position[0],$pose.position[1],$pose.position[2],$pose.angles[0],$pose.angles[1],$pose.angles[2]));Start-Sleep -Milliseconds 700
 }
}
function Click-Probe {Send-XR @('trigger r 1');Start-Sleep -Milliseconds 180;Send-XR @('trigger r 0');Start-Sleep -Milliseconds 900}
try {
 Start-Take 'robco-build-command' 170
 Mark 'Existing outpost with original squad'
 Send-XR @('hand l to grip -.25 .8 -.32 -8 50 -8 1200','hand r to grip .2 .85 -.35 5 55 5 1200','head to 0 1.1 0 -10 -7 0 1500');Start-Sleep -Seconds 3
 Assert-Equal (Get-Native 'Call aaaWFBuildCatFN 0') 1 'Native build catalog opens'
 $target=Get-Native 'ListGetFormIndex aaaWFFortPlanItems aaaWFPlanJunkWall1'
 for($i=0;$i -lt 25;$i++){if((Get-Native 'aaaObjectPlaceingQuest.FormListIndex') -eq $target){break};Send-XR @('stick r 0 -1');Start-Sleep -Milliseconds 130;Send-XR @('stick r 0 0');Start-Sleep -Milliseconds 330}
 Send-XR @('hand l to grip -.12 1.0 -.4 -8 50 -8 1200','hand r to grip .22 .92 -.12 5 55 5 1200','head to 0 1.1 0 0 -20 0 1200');Start-Sleep -Seconds 2
 Assert-Equal (Snapshot).screen 1 'Build catalog rendered on device'
 Assert-Equal (Get-Native 'GetUIFloat "HUDMainMenu/WFBuild/_on"') 0 'Original builder overlay is hidden'
 Mark 'Workshop controls stay on device'
 Point-Screen .85 .65;Assert-Equal (Snapshot).hovered 110 'Probe selects Workshop tools';Click-Probe
 Assert-Equal (Snapshot).page 1 'Workshop tools page opens on device';Save-Eyes 'field-workshop-tools'|Out-Host
 Start-Sleep -Seconds 2;Send-XR @('btn b press 180');Start-Sleep -Seconds 1
 Assert-Equal (Snapshot).page 0 'B returns to placement screen'
 Mark 'Grip and sweep then release to inspect'
 Send-XR @('hand r to grip .20 .85 -.35 -12 48 5 1300');Start-Sleep -Milliseconds 1400
 Send-XR @('grip r 1','hand r to grip .20 .85 -.35 12 48 5 1800');Start-Sleep -Seconds 2
 Send-XR @('grip r 0');Start-Sleep -Seconds 2
 Assert-Equal (Snapshot).valid 1 'Collision-tested build surface exists'
 Save-Eyes 'field-workshop-preview'|Out-Host
 Send-XR @('btn a press 180');Start-Sleep -Seconds 2
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 5 'Native build confirmation on device'
 Mark 'Confirm construction using original Forts system'
 Send-XR @('btn a press 180');Start-Sleep -Seconds 2
 $wall=Get-Native 'Call (CompileScript "FCSettlementFind.txt") aaaWFPropJunkWall1'
 Assert-Equal ($wall -ne 0) $true 'Built wall exists as native world reference'
 $wallHex=('{0:X8}' -f ([long]$wall -band 4294967295))
 Send-XR @('btn b press 1700');Start-Sleep -Seconds 2
 Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.Stage') 0 'Exit building restores native stage'
 Mark 'Command mode on the same terminal'
 Send-Game @('ResetQuest J3XRadioMenu','StartQuest J3XRadioMenu')|Out-Null
 Send-XR @('hand r to grip .22 .92 -.12 5 55 5 1000');Start-Sleep -Seconds 2
 Point-Screen .4 .39;Assert-Equal (Snapshot).hovered 201 'Probe selects squad orders';Click-Probe
 Assert-Equal (Snapshot).deviceMenu 1 'Squad orders are on device'
 Save-Eyes 'field-command-squad'|Out-Host
 # Original index2 = hold/guard, after switch-squad and follow.
 Point-Screen .20 .48;Assert-Equal (Snapshot).hovered 202 'Probe selects native guard order';Click-Probe
 Start-Sleep -Seconds 2
 Assert-Equal (Get-Native 'J3XAlphaSquadGlobalCommand') 1 'Original Alpha squad guard order'
 Mark 'Original AI receives guard order'
 Send-XR @('hand l to grip -.25 .75 -.25 -8 50 -8 1400','hand r to grip .2 .75 -.28 5 55 5 1400','head to 0 1.1 0 0 -5 0 1400');Start-Sleep -Seconds 3
 Save-Eyes 'field-base-troops'|Out-Host
 Send-XR @('btn b press 180');Start-Sleep -Seconds 1
 Send-Game @('save "FC_RobCo_FieldKit_Test"')|Out-Null;Start-Sleep -Seconds 2
 Mark 'Base and squad saved'
 Finish-Take
 $proof=[ordered]@{wall=$wallHex;troops=$troops;save='FC_RobCo_FieldKit_Test';guardOrder=(Get-Native 'J3XAlphaSquadGlobalCommand')}
 $proof|ConvertTo-Json|Set-Content "$script:Guide\base-proof.json"
 Send-Game @('load FC_RobCo_FieldKit_Test')|Out-Null;Start-Sleep -Seconds 7
 Assert-Equal (Get-Native 'J3XAlphaSquadGlobalCommand') 1 'Squad guard assignment survives reload'
 Assert-Equal (Get-Native ('IsFormValid (StringToRef "'+$wallHex+'")')) 1 'Built wall survives reload'
 foreach($ref in $troops){Assert-Equal (Get-Native ('IsFormValid (StringToRef "'+$ref+'")')) 1 'Original soldier survives reload'}
 Save-Eyes 'field-base-reloaded'|Out-Host
 Write-Output 'PASS: build, device tools, native squad order and persistence'
} finally {Stop-Take}
