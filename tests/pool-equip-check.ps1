. "$PSScriptRoot\pool-equipment-helpers.ps1"
function Open-PoolWheel([string]$h){
 $view=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 Send-XR @(("head to {0:F4} {1:F4} {2:F4} 0 -15 0 900" -f $view.head.pos[0],$view.head.pos[1],$view.head.pos[2]));Start-Sleep -Milliseconds 1100
 Send-XR @('input clear');Park-Hands
 $other=if($h -eq 'l'){'r'}else{'l'}
 Send-XR @("thumbrest $other on");Start-Sleep -Milliseconds 180
 Send-XR @("thumbrest $h on");Start-Sleep -Milliseconds 90
 Send-XR @("thumbrest $h off");Start-Sleep -Milliseconds 110
 Send-XR @("thumbrest $h on");Start-Sleep -Milliseconds 150
}
Load-PoolEquipment
$before=Get-Native 'player.GetItemCount 00004346'
Send-Game @('Call ({ref cue} => player.AddItem cue 2) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "800")')|Out-Null
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'player.GetItemCount 00004346') ($before+2) 'Taken miscellaneous cues become real weapons one for one'|Out-Host
Assert-Equal (Get-Native 'Call ({ref cue} => player.GetItemCount cue) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "800")') 0 'No unusable cue remains in Misc inventory'|Out-Host
Assert-Equal (Get-Native 'player.GetEquippedObject 5') 17222 'Taken cue becomes selected native weapon'|Out-Host
Send-Game @('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1')|Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool mode begins'|Out-Host
function Draw-PoolCue {
Open-PoolWheel 'r'
$chosen=$null
for($page=0;$page -lt 8;$page++){
 $a=Get-Addon
 Assert-Equal $a.openHand 1 'Weapon wheel works in pool'|Out-Host
 $chosen=@($a.previews|Where-Object form -eq 17222)|Select-Object -First 1
 if($chosen){break}
 Send-XR @('btn a press 160');Start-Sleep -Milliseconds 350
}
if(!$chosen){throw 'Native Pool Cue is missing from weapon wheel'}
foreach($offset in @(.25,.25,.08,0,0)){
 Get-Addon|Out-Null
 $pose=(& python "$PSScriptRoot\pool-weapon-pose.py" wheel $offset)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw 'Wheel pose failed'}
 Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} 0 45 0 450" -f $pose.position[0],$pose.position[1],$pose.position[2]))
 Start-Sleep -Milliseconds 550
 if((Get-Addon).openHand -lt 0){break}
}
Start-Sleep -Milliseconds 1400
}
Draw-PoolCue
Send-XR @('input clear','head to 0 1.1 0 0 -30 0 500','hand r to grip .20 .78 -.40 0 45 0 500','hand l to grip -.20 .78 -.45 0 45 0 500')
Start-Sleep -Milliseconds 750
Assert-Equal (Get-Native 'player.IsWeaponOut') 1 'Pool Cue is actually drawn in the hand'|Out-Host
Assert-Equal (Get-Addon).weaponHand 1 'Cue uses normal right-hand selector hold'|Out-Host
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
$w|ConvertTo-Json -Depth 6|Set-Content "$script:Repo\work\pool-equipment\equipped-cue-check.json"
Save-Eyes 'pool-native-cue-in-hand'|Out-Host
function Cue-Pose([string]$Mode,[string]$Hand){
 $pose=(& python "$PSScriptRoot\pool-weapon-pose.py" $Mode)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0){throw "Cue pose $Mode failed"}
 Send-XR @(("hand {0} to grip {1:F5} {2:F5} {3:F5} {4:F3} {5:F3} {6:F3} 600" -f $Hand,$pose.position[0],$pose.position[1],$pose.position[2],$pose.angles[0],$pose.angles[1],$pose.angles[2]))
 Start-Sleep -Milliseconds 800
}
Send-XR @('hand r to grip .08 .78 .02 0 0 0 600','hand l to grip -.25 .78 -.55 0 0 0 600');Start-Sleep -Milliseconds 800
for($i=0;$i -lt 2;$i++){Cue-Pose 'rear' 'r'}
Save-Eyes 'pool-cue-rear-cradle'|Out-Host
for($i=0;$i -lt 2;$i++){Cue-Pose 'bridge' 'l'}
for($i=0;$i -lt 3;$i++){Cue-Pose 'bridge_place' 'l'}
Send-XR @('trigger l .85');Start-Sleep -Milliseconds 500
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
$w|ConvertTo-Json -Depth 6|Set-Content "$script:Repo\work\pool-equipment\paired-cue-check.json"
Save-Eyes 'pool-cue-paired-bridge'|Out-Host
Assert-Equal ($w.pairedSequence -gt 0) $true 'Cue pose comes from completed native publication'|Out-Host
Assert-Equal $w.bridgeLatched $true 'Left trigger enters stance near a supported bridge'|Out-Host
Send-XR @('hand l to grip -.30 .70 -.10 0 0 0 600');Start-Sleep -Milliseconds 800
$w=Get-Content "$script:Session\pool-weapon.json" -Raw|ConvertFrom-Json
Assert-Equal $w.bridgeLatched $false 'Moving away returns native free hand'|Out-Host
Save-Eyes 'pool-cue-bridge-released'|Out-Host
Send-XR @('input clear','btn b press 180');Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Exit restores normal play with cue still selected'|Out-Host
Assert-Equal (Get-Native 'player.GetEquippedObject 5') 17222 'Leaving pool preserves selected weapon'|Out-Host
