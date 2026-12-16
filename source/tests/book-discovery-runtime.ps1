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
$places=@(
 @{key='Goodsprings';plugin='FalloutNV.esm';anchor='10A47F';cell='GSGeneralStore';y=-65;yaw=0},
 @{key='DocMitchell';plugin='FalloutNV.esm';anchor='103E53';cell='GSDocMitchellHouse';y=-65;yaw=0},
 @{key='Vault101';plugin='Fallout3.esm';anchor='053453';cell='Vault101d';y=75;yaw=180},
 @{key='Moira';plugin='Fallout3.esm';anchor='015884';cell='MegatonCratersideSupply';y=65;yaw=180}
)
$out="$script:Repo\outputs\book-locations";New-Item -ItemType Directory -Force $out|Out-Null
$found=@{};$form='{0:X8}' -f [uint32](Get-Addon).book.form
foreach($place in $places){
 $key=$place.key
 Send-Game "coc $($place.cell)"|Out-Null;Start-Sleep -Seconds 3
 $anchor=Ref ('GetFormFromMod "{0}" "{1}"' -f $place.plugin,$place.anchor)
 Assert-Equal ($anchor -ne '00000000') $true "$key anchor resolved"
 Send-Game @("player.MoveTo $anchor 0 $($place.y) 0","player.SetAngle Z $($place.yaw)")|Out-Null
 Start-Sleep -Seconds 4
 Assert-Equal (Get-Native ('player.AuxVarGetFlt "_FC.Book.Find.{0}"' -f $key)) 1 "$key copy placed once"
 $id=Ref ('player.AuxVarGetRef "_FC.Book.FindRef.{0}"' -f $key);$found[$key]=$id
 $probe=Target $id
 Assert-Equal $probe.ok $true "$key physical book visible in loaded scene"
 $rest=(Target $id).tracking[1];Start-Sleep -Milliseconds 700
 Assert-Equal ([Math]::Abs((Target $id).tracking[1]-$rest) -lt .005) $true "$key copy settled"
 # Turn the player with native locomotion before the small head glance.
 # This keeps the hands in front of the body instead of twisting the neck sideways.
 Send-XR 'head pose 0 1.1 0 0 -25 0'
 for($turn=0;$turn -lt 16;$turn++){
  $v=(Target $id).tracking
  $bearing=[Math]::Atan2($v[0],-$v[2])*180/[Math]::PI
  if([Math]::Abs($bearing) -lt 18){break}
  $direction=if($bearing -gt 0){1}else{-1}
  Send-XR "stick r $direction 0";Start-Sleep -Milliseconds 140
  Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 180
 }
 $target=(Target $id).tracking
 $yaw=[Math]::Atan2(-$target[0],-$target[2])*180/[Math]::PI
 $pitch=[Math]::Atan2($target[1]-1.1,[Math]::Sqrt($target[0]*$target[0]+$target[2]*$target[2]))*180/[Math]::PI
 Send-XR @(("head to 0 1.1 0 {0:F2} {1:F2} 0 1000" -f $yaw,($pitch+8)),'hand l to grip -.3 .65 -.1 0 0 0 700','hand r to grip .3 .65 -.1 0 0 0 700');Start-Sleep -Milliseconds 1200
 Save-Eyes "book-location-$key"|Out-Null
 Send-XR 'video on'
 $gameId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
 $record=Start-Process -FilePath 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @("`"$PSScriptRoot\record-eyes.py`"",'--pid',$gameId,'--out',"`"$out\$key.mp4`"",'--seconds',8,'--fps',30) -WindowStyle Hidden -PassThru
 try{
  Start-Sleep -Seconds 2;Send-XR ("head to .025 1.1 0 {0:F2} {1:F2} 0 4500" -f ($yaw+4),($pitch+12));Start-Sleep -Seconds 5
  if(!$record.WaitForExit(6000)){throw 'Location capture exceeded bound'}
  Assert-Equal $record.ExitCode 0 "$key recording encoded"
 }finally{Send-XR 'video off';if(!$record.HasExited){Stop-Process -Id $record.Id -Force}}
}
# Test a real pickup at the final location and persist its claimed state.
$before=Get-Native "player.GetItemCount $form"
PickupBook $found.Moira
Assert-Equal (Get-Addon).nativeGrabRef ([Convert]::ToUInt32($found.Moira,16)) 'Discovery copy uses normal physical grip'
Send-XR 'btn x press 150';Start-Sleep -Seconds 1;Send-XR 'grip l 0'
Assert-Equal (Get-Native "player.GetItemCount $form") ($before+1) 'Discovery book can be taken without replacing an owned copy'
Send-Game 'save FC_QA_BookDiscovery'|Out-Null;Start-Sleep -Seconds 1
Send-Game 'load FC_QA_BookDiscovery'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
foreach($place in $places){Assert-Equal (Get-Native ('player.AuxVarGetFlt "_FC.Book.Find.{0}"' -f $place.key)) 1 "$($place.key) once-only flag persists"}
Assert-Equal (Get-Native "player.GetItemCount $form") ($before+1) 'Save/reload does not duplicate the taken discovery copy'
Send-Game 'sc_features'|Out-Null;Start-Sleep -Milliseconds 400
Send-Game 'sc_feature_event 22'|Out-Null;Start-Sleep -Milliseconds 300
Send-Game 'sc_feature_event 24'|Out-Null;Start-Sleep -Milliseconds 500
Assert-Equal (((Get-Addon).featureMask -band (1 -shl 22)) -eq 0) $true 'Book opt-in switch is off'
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Assert-Equal (Get-Native 'player.AuxVarGetFlt "_FC.Book.Find.Goodsprings"') 0 'Fresh save with book disabled leaves ESP placement disabled'
Assert-Equal (Target $found.Goodsprings).ok $false 'Disabled discovery copy has no active scene model'
$found|ConvertTo-Json|Set-Content "$out\references.json"
Write-Output 'PASS four physical discovery placements, opt-in, pickup and save persistence'
