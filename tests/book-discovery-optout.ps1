. "$PSScriptRoot\runtime-helpers.ps1"
function Target([string]$Ref){Send-Game "sc_target $Ref"|Out-Null;Get-Content "$script:Session\target-probe.json" -Raw|ConvertFrom-Json}
function MoveBook([string]$Ref,[double[]]$P){
 $t=Target $Ref;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $q=@();for($j=0;$j -lt 3;$j++){$q+=($s.handL.pos[$j]+$P[$j]-$t.tracking[$j])}
 Send-XR ('hand l to grip {0:F5} {1:F5} {2:F5} 78.74 13.11 -130.72 1600' -f $q[0],$q[1],$q[2]);Start-Sleep -Milliseconds 1850
}
function PickupBook([string]$Ref){
 Send-XR 'grip l 0';Start-Sleep -Milliseconds 150
 for($i=0;$i -lt 4;$i++){
  $a=Get-Addon;$t=Target $Ref;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
  $q=@();for($j=0;$j -lt 3;$j++){$q+=($s.handL.pos[$j]+$t.tracking[$j]-$a.nativeGripTracking[0][$j])};$q[1]+=.015
  Send-XR ('hand l to grip {0:F5} {1:F5} {2:F5} 78.74 13.11 -130.72 1200' -f $q[0],$q[1],$q[2]);Start-Sleep -Milliseconds 1400
  Send-XR 'grip l 1';Start-Sleep -Milliseconds 400
  if((Get-Addon).nativeGrabRef -eq [Convert]::ToUInt32($Ref,16)){return}
  Send-XR 'grip l 0'
 }
 throw 'Book could not be picked up with native left grip'
}

Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -32 0','btn a press 150')
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set timescale to 0','TogglePipBoyLight 0')|Out-Null
function Ref([string]$Expression){
 $line=Send-Game "expr $Expression"|Where-Object {$_ -like '*TEST EXPR*'}|Select-Object -Last 1
 if($line -notmatch 'ok=1 type=2 number=[^ ]+ form=([0-9A-F]+)'){throw "Reference expression failed: $line"}
 return $Matches[1]
}
Send-Game 'sc_features'|Out-Null;Start-Sleep -Milliseconds 400
Send-Game 'sc_feature_event 22'|Out-Null;Start-Sleep -Milliseconds 300
Send-Game 'sc_feature_event 24'|Out-Null;Start-Sleep -Milliseconds 500
Assert-Equal (((Get-Addon).featureMask -band (1 -shl 22)) -eq 0) $true 'Book opt-in switch is off'
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Assert-Equal (Get-Native 'player.AuxVarGetFlt "_FC.Book.Find.Goodsprings"') 0 'Fresh save with book disabled leaves ESP placement disabled'
Assert-Equal (Target (Ref 'GetFormFromMod "Filthy Casual Controls Book.esp" "802"')).ok $false 'Disabled discovery copy has no active scene model'

Write-Output 'PASS discovery references remain inactive with book feature disabled'
