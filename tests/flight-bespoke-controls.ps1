. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -5 0','btn a press 180')
Send-Game @('load SC_QA_scope_autosave')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('set GameHour to 12')|Out-Null
Send-Game @('player.SetPos X -72500','player.SetPos Y 2000')|Out-Null
Get-Native 'Call (CompileScript "FCVertibirdTest.txt") 2'|Out-Null
Start-Sleep -Seconds 3
foreach($name in 'Player Vertibird.esm','Player Vertibird TTW Patch.esp','Vertibird Player Home - pilot inside.esp'){Assert-Equal (Get-Native ('IsModLoaded "'+$name+'"')) 1 ($name+' loaded')}
Assert-Equal ((Get-Native 'GetFormFromMod "Vertibird Player Home - pilot inside.esp" "000C20"') -ne 0) $true 'Pilot seat reference resolves'
Send-Game @('coc PVHVertibirdInteriorCell')|Out-Null;Start-Sleep -Seconds 4
# Interior already captured in the dependency smoke check.
Get-Native 'Call (CompileScript "FCVertibirdTest.txt") 0'|Write-Output
Start-Sleep -Seconds 2
# Pilot seat already captured.
Get-Native 'Call (CompileScript "FCVertibirdTest.txt") 1'|Write-Output
Start-Sleep -Seconds 2
# Prompt already captured.
(Get-Addon)|ConvertTo-Json -Depth 14|Set-Content "$script:Repo\work\vertibird\prompt-state.json"
Send-XR @('btn a press 180');Start-Sleep -Seconds 12
Assert-Equal (Get-Native 'GetVariable "Piloting" (GetFormFromMod "Player Vertibird.esm" "000AE7")') 1 'Native pilot seat starts flight'
function Flight-State {Get-Content "$script:Session\flight-state.json" -Raw|ConvertFrom-Json}
$until=[DateTime]::UtcNow.AddSeconds(35)
do{
 $f=Flight-State;if($f.live -eq 1 -and $f.controlling -eq 1){break}
 if((Get-Addon).menu){Send-XR @('btn a press 150');Start-Sleep -Milliseconds 350}
 Start-Sleep -Milliseconds 250
}while([DateTime]::UtcNow -lt $until)
$f|ConvertTo-Json|Write-Output
Assert-Equal $f.live 1 'Quest inputs are fresh and flight controls enabled'
Assert-Equal $f.controlling 1 'Native takeoff finished and pilot has control'
if(Get-Command Mode-Check -ErrorAction SilentlyContinue){Mode-Check 'vehicles.flight' 'robco-flight-active'}
Send-Game @('player.SetWeaponOut 0')|Out-Null
Send-XR @('input clear','head to 0 1.1 0 0 -28 0 700')
Start-Sleep -Milliseconds 900
function Flight-Control {Get-Content "$script:Session\flight-control.json" -Raw|ConvertFrom-Json}
$fc=Flight-Control
Send-XR @('stick r .7 .7','stick l .7 .7');Start-Sleep -Milliseconds 400
Assert-Equal ((Flight-State).sx -eq 0 -and (Flight-State).sy -eq 0 -and (Flight-State).buttons -eq 0) $true 'Ungipped flight sticks cannot command flight or lift'
Send-XR @('stick r 0 0','stick l 0 0')
for($h=0;$h -lt 2;$h++){
 $side=if($h){'r'}else{'l'};$p=$fc.sockets[$h]
 # Acquire slightly off-centre, as a real reach would. The rendered palm
 # should settle onto the socket without steering from its own correction.
 $offset=if($h){.035}else{0}
 Send-XR @(("hand {0} to grip {1:F5} {2:F5} {3:F5} 0 20 0 1000" -f $side,($p[0]+$offset),($p[1]-(Get-Addon).heightOffset),$p[2]))
}
Start-Sleep -Milliseconds 1200
Send-XR @('grip r .9');Start-Sleep -Milliseconds 500
Assert-Equal (Flight-Control).gripped[1] 1 'Right hand holds the visible flight control'
Assert-Equal (Flight-Control).gripped[0] 0 'Other hand stays free'
Assert-Equal ([Math]::Abs((Flight-Control).x) -lt .03) $true 'Off-centre acquisition does not steer the aircraft'
$socket=(Flight-Control).sockets[1];$palm=(Get-Addon).nativeGripTracking[1]
$errorSquared=0;for($axis=0;$axis -lt 3;$axis++){$errorSquared+=[Math]::Pow($socket[$axis]-$palm[$axis],2)}
Assert-Equal ([Math]::Sqrt($errorSquared) -lt .01) $true 'Off-centre grip settles within 1 cm of the physical handle'
Save-Eyes 'flight-control-right-grip'
$pose=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).handR.pos
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} 0 20 0 900" -f $pose[0],$pose[1],($pose[2]-.07)))
Start-Sleep -Milliseconds 1100
Assert-Equal ((Flight-State).sy -gt .2) $true 'Physical control drives native flight'
Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} 0 20 0 900" -f $pose[0],$pose[1],$pose[2]))
Start-Sleep -Milliseconds 1100
$left=(Flight-Control).sockets[0]
Send-XR (("hand l to grip {0:F5} {1:F5} {2:F5} 0 20 0 700" -f $left[0],($left[1]-(Get-Addon).heightOffset),$left[2]))
Start-Sleep -Milliseconds 900
Send-XR @('grip l .9');Start-Sleep -Milliseconds 500
Assert-Equal (Flight-Control).gripped[0] 1 'Left hand independently holds collective'
Send-XR @('stick r -.5 -.5');Start-Sleep -Milliseconds 400
Assert-Equal ((Flight-State).sx -lt -.45 -and (Flight-State).sy -lt -.45) $true 'Thumbstick overrides both physical flight grips'
Send-XR @('stick r 0 0')
Assert-Equal (Flight-Control).separateCollective 1 'Cyclic and collective use independent hinges'
$lp=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).handL.pos
Send-XR (("hand l to grip {0:F5} {1:F5} {2:F5} 0 20 0 800" -f $lp[0],($lp[1]+.10),$lp[2]))
Start-Sleep -Milliseconds 1100
Assert-Equal ((Flight-Control).lift -gt .25) $true 'Lifting collective commands climb'
Send-XR (("hand l to grip {0:F5} {1:F5} {2:F5} 0 20 0 800" -f $lp[0],$lp[1],$lp[2]))
Start-Sleep -Milliseconds 1000
Save-Eyes 'flight-control-both' 
Send-XR @('head to 0 1.1 0 -25 -28 0 1200');Start-Sleep -Milliseconds 1300
Save-Eyes 'flight-left-seat-look-left'
Send-XR @('head to 0 1.1 0 25 -28 0 1600');Start-Sleep -Milliseconds 1700
Save-Eyes 'flight-left-seat-look-right'
Send-XR @('head to 0 1.1 0 0 -28 0 1200');Start-Sleep -Milliseconds 1300
Send-XR @('grip r 0');Start-Sleep -Milliseconds 350
Assert-Equal (Flight-Control).gripped[1] 0 'Right grip releases without releasing left'
Assert-Equal (Flight-Control).gripped[0] 1 'Left hand keeps control'
Send-XR @('grip l 0');Start-Sleep -Milliseconds 350
Assert-Equal (Flight-Control).gripped[0] 0 'Left grip releases normally'
Send-XR @('stick r -.8 .8','stick l -.8 -.8');Start-Sleep -Milliseconds 450
Assert-Equal ((Flight-State).sx -eq 0 -and (Flight-State).sy -eq 0 -and (Flight-State).buttons -eq 0) $true 'Released handles disable both thumbsticks immediately'
Send-XR @('stick r 0 0','stick l 0 0')
# Reach the head with bare hands, then with held triggers; no positional pause.
& "$PSScriptRoot\vehicle-radio-check.ps1"
foreach($h in 'l','r'){
 Send-XR @("hand $h to grip 0 1.1 -.05 0 0 0 800");Start-Sleep -Milliseconds 1000
 Assert-Equal (Get-Native 'MenuMode') 0 'Bare head-level reach does not open a menu'
 Send-XR @("trigger $h 1");Start-Sleep -Milliseconds 450
 Assert-Equal (Get-Native 'MenuMode') 0 'Flight trigger near the head does not activate native wrist menu'
 Send-XR @("trigger $h 0")
 Park-Hands
}
& "$PSScriptRoot\mounted-gun-check.ps1"
Send-XR @('btn b press 350');Start-Sleep -Seconds 2
Assert-Equal ((Flight-State).landing -gt 0) $true 'Quest B requests native landing'
$deadline=[DateTime]::UtcNow.AddSeconds(30)
do {Start-Sleep -Seconds 1;$piloting=Get-Native 'GetVariable "Piloting" (GetFormFromMod "Player Vertibird.esm" "000AE7")'}while($piloting -eq 1 -and [DateTime]::UtcNow -lt $deadline)
Assert-Equal $piloting 0 'Native landing completes'
Assert-Equal (Get-Native 'player.GetDead') 0 'Pilot survives the landing'
Assert-Equal (Get-Native 'GetPlayerControlsDisabled') 0 'Native landing restores on-foot controls'
Save-Eyes 'vertibird-flight-landing'
