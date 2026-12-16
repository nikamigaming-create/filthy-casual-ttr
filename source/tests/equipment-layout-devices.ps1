. "$PSScriptRoot/equipment-device-input.ps1"
function Check-Device([int]$arm){
    Choose 'Controller mapping'
    Assert-Equal (Page).controllerPicture $true 'Installed controller model artwork is present in remapping'
    Shot "$arm-controller"
    Button b
    Assert-Equal (Page).title 'GENERAL SETTINGS' 'B closed controller mapping'
    Start-Sleep -Milliseconds 600
    Grip l
    Assert-Equal (Page).onArm $arm 'Correct Equipment device'
    if(!$arm){
        Save-Eyes 'equipment-pointer-frame'|Out-Null
        Point-Click .21 .22
        Assert-Equal (Page).title 'HOLSTER PROFILES' 'Pointer trigger opened the first visible row'
        Point-Click .16 .78
        Assert-Equal (Page).title 'EQUIPMENT' 'Pointer Back returned to the parent'
    }
    Choose 'Holsters'
    Assert-Equal (Page).layoutSlots 8 'Shows eight physical holster positions'
    Push 1 0
    Shot "$arm-holsters-a"
    Push 1 0
    Shot "$arm-holsters-b"
    Button b
    Choose 'Wheels'
    foreach($side in @(@('Weapon wheel','Sidearms','10mm Pistol',0x434F,'weapon'),@('Consumable wheel','Field kit','Stimpak',0x15169,'aid'))){
        Choose $side[0]
        Choose $side[1]
        Choose 'Slot 2'
        Choose 'Clear slot'
        $priorValue=(Page).values[1]
        Assert-Equal $priorValue 'Empty' 'Start with an empty draft slot'
        Choose 'Slot 2'
        for($i=0;$i -lt 40 -and (Page).labels -notcontains $side[2];$i++){Choose 'Inventory page'}
        Focus $side[2]
        Assert-Equal (Page).layoutForms[1] $side[3] 'Highlighted owned item appears before confirming'
        Assert-Equal (Page).layoutFocus 1 'Correct radial slot is outlined'
        Shot "$arm-$($side[4])-candidate"
        Button b
        Assert-Equal (Page).values[1] $priorValue 'Back preserved the original assignment'
        if($arm){
            Send-XR @('head to 0 1.11 0 6 -32 0 500','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 550','hand r to grip .31 .74 -.32 5 36 9 500')
            Start-Sleep -Milliseconds 700
        }
        $script:filmingWrist=[bool]$arm
        Start-Take "$arm-$($side[4])"
        Start-Sleep -Milliseconds 900
        Choose 'Slot 2'
        for($i=0;$i -lt 40 -and (Page).labels -notcontains $side[2];$i++){Choose 'Inventory page'}
        Focus $side[2]
        Start-Sleep -Milliseconds 1450
        Button a
        Assert-Equal (Page).values[1] $side[2] 'Slot assignment is visible in the draft'
        Assert-Equal (Page).layoutForms[1] $side[3] 'Draft and preview resolve to the same form'
        Shot "$arm-$($side[4])-assigned"
        Choose 'Save profile'
        Assert-Equal (Page).note 'Profile saved.' 'A on Save persists the layout'
        Start-Sleep -Milliseconds 900
        Button b
        Choose $side[1]
        Assert-Equal (Page).values[1] $side[2] 'Reopened saved slot contains the assigned item'
        Focus 'Slot 2'
        Start-Sleep -Milliseconds 1300
        Finish-Take
        $script:filmingWrist=$false
        if($arm){
            Send-XR @('head to 0 1.11 0 8 -29 0 350','hand l to grip -.07 .97 -.45 -12 47 152 400','hand r to grip -.045 .96 -.28 0 -15 0 400')
            Start-Sleep -Milliseconds 600
        }
        Button b;Button b
    }
    Button b
    Assert-Equal (Page).layoutSlots 0 'Layout is cleared on Equipment home'
    Grip r
}
Send-XR @('capture off','spectator off','input clear','profile touch','head valid on')
Start-Sleep -Seconds 8
Send-Game 'load FC_Arcade_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0','player.AddItem Weap10mmPistol 1 1','player.AddItem Stimpak 2 1','SetHotkeyItem 1 Weap10mmPistol')|Out-Null
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 350
for($i=0;$i -lt 6;$i++){Grip r;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 350
Check-Device 1
Category
Park-Hands
Send-Game 'TogglePipBoy 1002'|Out-Null
Start-Sleep -Milliseconds 850
for($i=0;$i -lt 3 -and (Get-Native 'GetActiveMenuMode') -ne 1023;$i++){Category}
Category
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Fourth category owns full-size Equipment'
Check-Device 0
