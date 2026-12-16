. "$PSScriptRoot/equipment-device-input.ps1"
. "$PSScriptRoot/wheel-reach-input.ps1"
function Field-Take([string]$label,[scriptblock]$actions){
    Start-Take "field-$label"
    $failure=$null
    try { & $actions } catch { $failure=$_ }
    try { Finish-Take } catch { if(!$failure){throw};Write-Warning $_ }
    if($failure){throw $failure}
}
function Holsters {
    for($i=0;$i -lt 10;$i++){
        try{$w=Get-Content "$script:Session/physical-workshop.json" -Raw|ConvertFrom-Json;if($w.pid -eq $gameId){return $w}}catch{}
        Start-Sleep -Milliseconds 60
    }
    throw 'Missing live holster positions'
}
Send-XR @('capture off','spectator off','input clear','profile touch','head valid on')
Start-Sleep -Seconds 7
$replay=$env:FC_EQUIPMENT_REPLAY
if($replay -and $replay -notmatch '^FC_EquipmentField_\d+$'){throw 'Unknown replay fixture'}
if($replay){
    Send-Game "load $replay"|Out-Null;Start-Sleep -Seconds 7
    Send-XR 'head to 0 1.10 0 0 -16 0 450'
    Park-Hands;Start-Sleep -Milliseconds 700
    $nine=0xE3778
}else{
Send-Game 'load FC_Arcade_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
Park-Hands
Send-Game @('CloseAllMenus','player.SetWeaponOut 0','player.AddItem Weap10mmPistol 1 1','player.AddItem WeapNV9mmPistol 1 1','player.AddItem Stimpak 2 1','SetHotkeyItem 1 WeapNV9mmPistol','SetHotkeyItem 2 Weap10mmPistol')|Out-Null
$nine=Get-Native 'GetHotkeyItem 1'
Assert-Equal $nine 0xE3778 'QA forearm hotkey holds the 9mm'
Assert-Equal (Get-Native 'GetHotkeyItem 2') 0x434F 'QA thigh hotkey holds the 10mm'
$health=Get-Native 'player.GetAV Health'
if($health -gt 45){Send-Game 'player.DamageAV Health 25'|Out-Null}
Send-XR 'head to 0 1.11 0 8 -29 0 500'
Start-Sleep -Milliseconds 700
Send-XR @('hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 900
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 350
for($i=0;$i -lt 6;$i++){Grip r;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 350
Assert-Equal (Page).onArm 1 'Wrist FILTHY category opened in the world'
for($i=0;$i -lt 6 -and (Page).title -ne 'EQUIPMENT';$i++){Grip l}
Choose 'Wheels'
foreach($entry in @(@('Weapon wheel','Sidearms','10mm Pistol','WeaponWheel'),@('Consumable wheel','Field kit','Stimpak','AidWheel'))){
    Choose $entry[0]; Choose $entry[1]
    Choose 'Slot 2'
    for($i=0;$i -lt 32 -and (Page).labels -notcontains $entry[2];$i++){Choose 'Inventory page'}
    Choose $entry[2];Choose 'Save profile';Button b;Choose $entry[1]
    Assert-Equal (Page).values[1] $entry[2] 'Saved item read back from native profile'
    Field-Take $entry[3] {
        Focus 'Slot 2';Start-Sleep -Milliseconds 800
        Choose 'Use profile'
        Assert-Equal (Page).note 'Profile active.' 'Selected profile is active'
        Assert-Equal ((Page).values[1]) 'Active' 'Active profile is visible'
        Start-Sleep -Milliseconds 900
    }
    Button b
}
Button b;Choose 'Holsters'
if((Page).values[3] -ne 'ON'){Choose 'Previews'}
if((Page).values[4] -ne 'OFF'){Choose 'Edit markers'}
Field-Take 'HolsterProfile' {
    Choose 'Save current'
    Assert-Equal (Page).note 'Layout saved.' 'Saved native offsets and favorites'
    Choose 'Load layout'
    Assert-Equal (Page).note 'Layout loaded.' 'Activated saved native holster layout'
    Start-Sleep -Milliseconds 1100
}
Category
Park-Hands
Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native 'MenuMode') 0 'Wrist equipment returned to the world'
Send-Game "save FC_EquipmentField_$gameId"|Out-Null
Start-Sleep -Seconds 2
Send-Game "load FC_EquipmentField_$gameId"|Out-Null
Start-Sleep -Seconds 6
Assert-Equal (Get-Native 'MenuMode') 0 'Returned to gameplay with saved equipment active'
Send-XR @('input clear','head to 0 1.10 0 0 -16 0 450')
Park-Hands
Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'player.AuxVarGetFlt "_FC.WeaponWheel.Active"') 1 'Sidearms persisted into the reloaded game'
Start-Sleep -Milliseconds 1000
}
function WheelUse([string]$hand,[int]$expected,[int]$form){
    Open-ItemWheel $hand
    $a=Get-Addon
    Assert-Equal $a.openHand $expected 'Gameplay thumbrest gesture opened the expected wheel'
    $target=@($a.previews|Where-Object {($_.form -eq $form) -and ($_.slot -eq 1)})
    Assert-Equal $target.Count 1 'The real item appeared at the saved second slot'
    Start-Sleep -Milliseconds 1300
    # Slot two lies to the right of the center cap. That direction stays
    # measurable even when only one inventory item is assigned.
    $cap=@($a.previews|Where-Object slot -eq 6)[0]
    $dx=$target[0].center[0]-$cap.center[0];$dy=$target[0].center[1]-$cap.center[1]
    $length=[Math]::Sqrt($dx*$dx+$dy*$dy)
    if($length -lt 1){throw 'Missing tracked hand separation'}
    $basis=@(($dx/$length),($dy/$length))
    $handSign=if($expected){1}else{-1}
    Send-XR ("head to .11 1.10 -.20 0 -12 0 720")
    Send-XR ("hand {0} to grip {1} .88 -.38 0 55 0 660" -f $hand,(.31*$handSign))
    Start-Sleep -Milliseconds 780
    Touch-Slot 1 $expected $basis | Out-Null
    Assert-Equal (Get-Addon).openHand -1 'Touching the saved physical preview selected it'
    Start-Sleep -Milliseconds 700
}
if($env:FC_FIELD_START -notin 'Stim','HolsterUse'){
Field-Take 'Draw' {
    WheelUse r 1 0x434F
    Assert-Equal (Get-Native 'player.GetEquippedObject 5') 0x434F 'Native equipped form is the assigned 10mm pistol'
    Assert-Equal (Get-Native 'player.IsWeaponOut') 1 '10mm is drawn'
    Send-XR 'hand r to grip .13 .98 -.44 0 52 0 700'
    Start-Sleep -Milliseconds 1800
}
}
if($env:FC_FIELD_START -ne 'HolsterUse'){
Field-Take 'Stim' {
    Park-Hands
    Send-XR 'head to 0 1.10 0 0 -16 0 600';Start-Sleep -Milliseconds 700
    $doses=Get-Native 'player.GetItemCount Stimpak'
    $beforeHP=Get-Native 'player.GetAV Health'
    WheelUse l 0 0x15169
    Assert-Equal (Get-Addon).nativeStimHand 1 'The assigned Stimpak appears in the right hand'
    Assert-Equal (Get-Native 'player.GetItemCount Stimpak') $doses 'Selection alone preserved dose count'
    Send-XR @('head to 0 1.10 0 0 -33 0 500','hand r to grip .12 .90 -.40 0 45 0 600')
    Start-Sleep -Milliseconds 1600
    Send-XR 'hand r to grip .10 .70 -.50 0 30 0 750'
    Start-Sleep -Milliseconds 1000
    Send-XR 'trigger r 1';Start-Sleep -Milliseconds 350
    Send-XR 'hand r to grip .02 .67 .03 0 15 0 350';Start-Sleep -Milliseconds 1350
    Send-XR 'trigger r 0';Start-Sleep -Milliseconds 600
    Assert-Equal (Get-Native 'player.GetItemCount Stimpak') ($doses-1) 'The jab consumed exactly one dose'
    Assert-Equal (Get-Addon).nativeStimHand -1 'Native Stimpak interaction completed'
    $afterHP=Get-Native 'player.GetAV Health'
    Write-Output "Doses $doses -> $($doses-1). Health $beforeHP -> $afterHP."
}
}
function Holster-Reach([int]$slot){
    $w=Holsters
    $p=$w.markers[$slot]
    if(!($p[0] -or $p[1] -or $p[2])){throw "Slot $slot has no native position"}
    $peek=($env:FC_FOREARM_CLOSEUP -eq '1' -and $slot -eq 0)
    $nearX=if($peek){$p[0]+.103}else{$p[0]}
    Send-XR ("hand r to grip {0:F4} {1:F4} {2:F4} 0 25 0 750" -f $nearX,$p[1],$p[2])
    $visible=$false
    for($i=0;$i -lt 18;$i++){
        Start-Sleep -Milliseconds 65
        $w=Holsters
        if($w.previewSlot -eq ($slot+1) -and $w.previewWidth -gt 0){
            $visible=$true
            break
        }
    }
    Write-Output ("slot={0} position={1} preview={2} palm={3}" -f ($slot+1),($p -join ','),$w.previewSlot,($w.palmR -join ','))
    Assert-Equal $visible $true 'Approaching the slot displayed its item model'
    Assert-Equal $w.previewGlass 1 'The preview has its glass orb'
    if($peek){
        Start-Sleep -Milliseconds 200
        Save-Eyes "forearm-$gameId-preview"|Out-Null
        $p=(Holsters).markers[$slot]
        Send-XR ("hand r to grip {0:F4} {1:F4} {2:F4} 0 25 0 320" -f $p[0],$p[1],$p[2])
        Start-Sleep -Milliseconds 450
        $a=Get-Addon
        $hand=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).handR.pos
        $tracked=$a.nativeGripTracking[1]
        $target=@(($hand[0]+$p[0]-$tracked[0]),($hand[1]+$p[1]-$tracked[1]),($hand[2]+$p[2]-$tracked[2]))
        Send-XR ("hand r to grip {0:F4} {1:F4} {2:F4} 0 25 0 260" -f $target[0],$target[1],$target[2])
        Start-Sleep -Milliseconds 300
    }else{Start-Sleep -Milliseconds 700}
    Send-XR 'grip r 1';Start-Sleep -Milliseconds 360
    $picked=Get-Native 'player.GetEquippedObject 5'
    Send-XR 'hand r to grip .10 .95 -.43 0 48 0 580';Start-Sleep -Milliseconds 850
    $pulled=Get-Native 'player.GetEquippedObject 5'
    $script:whileHeld=Get-Native 'player.IsWeaponOut'
    Write-Output "While held weaponOut=$script:whileHeld"
    Send-XR 'grip r 0';Start-Sleep -Milliseconds 500
    Write-Output "Held $picked then pulled $pulled from hotkey $(Get-Native ('GetHotkeyItem '+($slot+1)))."
}
if ($env:FC_FOREARM_CLOSEUP -eq '1'){
    # Deliberately start from the old embedded slot and apply a saved profile
    # through the worn device. All subsequent item changes use controller input.
    Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
    Start-Sleep -Milliseconds 950
    Send-XR 'trigger r .99';Start-Sleep -Milliseconds 350
    for($i=0;$i -lt 6;$i++){Grip r;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
    Send-XR 'trigger r 0';Start-Sleep -Milliseconds 350
    for($i=0;$i -lt 6 -and (Page).title -ne 'EQUIPMENT';$i++){Grip l}
    Choose 'Holsters'
    if((Page).values[3] -ne 'ON'){Choose 'Previews'}
    Choose 'Save current'
    Assert-Equal (Page).note 'Layout saved.' 'Saved the centered legacy test slot'
    $old=(Holsters).markers[0]
    Choose 'Load layout'
    Assert-Equal (Page).note 'Layout loaded.' 'Applied the repaired slot through Equipment'
    Start-Sleep -Milliseconds 500
    $new=(Holsters).markers[0]
    $moved=[Math]::Sqrt([Math]::Pow($new[0]-$old[0],2)+[Math]::Pow($new[1]-$old[1],2)+[Math]::Pow($new[2]-$old[2],2))
    Write-Output "Socket movement $moved m: $old => $new"
    Assert-Equal ($moved -gt .065) $true 'Native grab socket moved away from the embedded location'
    Choose 'Load layout'
    Start-Sleep -Milliseconds 500
    $again=(Holsters).markers[0]
    $drift=[Math]::Sqrt([Math]::Pow($again[0]-$new[0],2)+[Math]::Pow($again[1]-$new[1],2)+[Math]::Pow($again[2]-$new[2],2))
    Assert-Equal ($drift -lt .012) $true 'Reopening the layout keeps the same forearm socket'
    Category;Park-Hands;Send-XR 'head to 0 1.10 0 0 -16 0 500';Start-Sleep -Milliseconds 850
    WheelUse r 1 0x434F
    Field-Take 'Forearm' {
        Send-XR 'hand r to grip .13 .98 -.44 0 52 0 650';Start-Sleep -Milliseconds 1350
        Assert-Equal (Get-Native 'player.GetEquippedObject 5') 0x434F 'Start with 10mm'
        Assert-Equal (Get-Native 'player.IsWeaponOut') 1 'Starting 10mm is drawn'
        Start-Sleep -Milliseconds 500
        Send-XR @('hand r to grip .29 .88 -.27 0 35 0 720','hand l to grip .065 .90 -.58 -25 28 20 950','head to 0 1.10 0 8 -33 0 700')
        Start-Sleep -Milliseconds 1100
        $p=(Holsters).markers[0]
        $yaw=[Math]::Atan2(-$p[0],-$p[2])*180/[Math]::PI
        $pitch=[Math]::Atan2($p[1]-1.1,[Math]::Sqrt($p[0]*$p[0]+$p[2]*$p[2]))*180/[Math]::PI
        Send-XR ("head to 0 1.10 0 {0:F1} {1:F1} 0 650" -f $yaw,$pitch)
        Start-Sleep -Milliseconds 850
        Assert-Equal (Get-Native 'GetHotkeyItem 1') $nine 'Native forearm favorite is the 9mm'
        Holster-Reach 0
        Assert-Equal $script:whileHeld 1 'Weapon is drawn during normal grip'
        Assert-Equal (Get-Native 'player.GetEquippedObject 5') $nine 'Forearm grip changed the equipped 10mm to the 9mm'
        Send-XR @('head to 0 1.10 0 0 -16 0 900','hand l to grip -.25 .77 -.25 0 20 0 800','hand r to grip .08 .99 -.43 -18 53 8 850')
        Start-Sleep -Milliseconds 2100
    }
    return
}
Field-Take 'HolsterUse' {
    Park-Hands
    Send-XR @('head to 0 1.10 0 12 -35 0 500','hand l to grip -.12 .84 -.35 -12 40 0 700')
    Start-Sleep -Milliseconds 1100
    Write-Output "Pre-draw equipped=$(Get-Native 'player.GetEquippedObject 5') weaponOut=$(Get-Native 'player.IsWeaponOut')"
    $start=(Holsters).markers[0]
    Send-XR 'hand l to grip .04 1.03 -.48 -12 55 0 600';Start-Sleep -Milliseconds 850
    $end=(Holsters).markers[0]
    $delta=[Math]::Sqrt([Math]::Pow($start[0]-$end[0],2)+[Math]::Pow($start[1]-$end[1],2)+[Math]::Pow($start[2]-$end[2],2))
    Assert-Equal ($delta -gt .035) $true 'Forearm holster followed the moving arm'
    $h=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).head.pos
    $yaw=[math]::Atan2($h[0]-$end[0],$h[2]-$end[2])*180/[math]::PI
    Send-XR ("head to 0 1.10 0 {0:F1} -47 0 600" -f $yaw);Start-Sleep -Milliseconds 800
    Holster-Reach 0
    $forearmSelection=Get-Native 'player.GetEquippedObject 5'
    Write-Output "Forearm selected=$forearmSelection. Checking actual draw after thigh."
    Write-Output "Forearm after release weaponOut=$(Get-Native 'player.IsWeaponOut')"
    Send-XR 'head to 0 1.10 0 15 -60 0 650';Start-Sleep -Milliseconds 850
    Holster-Reach 1
    Assert-Equal (Get-Native 'player.GetEquippedObject 5') 0x434F 'Thigh grip drew the assigned 10mm'
    Assert-Equal $script:whileHeld 1 'Thigh draw showed the weapon while holding it'
    Send-XR 'head to 0 1.10 0 18 -48 0 700';Start-Sleep -Milliseconds 850
    Holster-Reach 0
    Assert-Equal (Get-Native 'player.GetEquippedObject 5') $nine 'Gripping the forearm changed the equipped 10mm to the 9mm'
    Assert-Equal $script:whileHeld 1 'Forearm grip drew the 9mm while held'
}
