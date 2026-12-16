. "$PSScriptRoot\runtime-helpers.ps1"
$start=[datetime]::UtcNow
$stateFile=Join-Path $script:Session 'wrist-settings-state.json'
function Page {
    for($i=0;$i -lt 10;$i++){
        try {
            if ((Get-Item -LiteralPath $stateFile).LastWriteTimeUtc -gt $start){
                return (Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json)
            }
        }catch{}
        Start-Sleep -Milliseconds 40
    }
}
function Button([int]$id){
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id)|Out-Null
    Start-Sleep -Milliseconds 180
}
function Row([string]$name){
    $p=Page
    $row=[array]::IndexOf(@($p.labels),$name)
    if($row -lt 0){throw "Missing $name on $($p.title): $($p.labels -join ', ')"}
    if ($p.onArm){
        for($i=0;$i -lt $p.count -and (Page).selected -ne $row;$i++){
            Send-XR 'click r press 160'
            Start-Sleep -Milliseconds 340
        }
        Assert-Equal (Page).selected $row "Wrist selection reached $name"
        Send-XR 'btn a press 165'
        Start-Sleep -Milliseconds 370
    }else{
        for($i=0;$i -lt $p.count;$i++){
            $p=Page
            $first=[Math]::Max(0,[Math]::Min([int]$p.selected-2,[int]$p.count-5))
            if($row -ge $first -and $row -lt $first+5){
                Button (7120+$row-$first)
                return
            }
            if($row -lt $first){Button 7117}else{Button 7118}
        }
        throw "Cannot scroll to $name"
    }
}
function Back{
    if((Page).onArm){Send-XR 'btn b press 170'; Start-Sleep -Milliseconds 400}else{Button 7116}
}
function RightGrip {
    Send-XR 'grip r 1'
    Start-Sleep -Milliseconds 180
    Send-XR 'grip r 0'
    Start-Sleep -Milliseconds 420
}
Send-XR @('pace free 60','capture off','input clear','profile touch','head valid on','head pose 0 1.11 0 8 -29 0')
Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 9 -and (Get-Native 'GetActiveMenuMode') -eq 1001;$i++){
    Send-Game 'MenuTapKey 28'|Out-Null
    Start-Sleep -Milliseconds 400
}
Send-Game @('CloseAllMenus','player.SetWeaponOut 0','player.AddItem Weap10mmPistol 1 1','player.AddItem Stimpak 2 1')|Out-Null
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Send-XR 'trigger r .99'
Start-Sleep -Milliseconds 440
for($i=0;$i -lt 6;$i++){RightGrip;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
Send-XR 'trigger r 0'
Start-Sleep -Milliseconds 450
for($i=0;$i -lt 8 -and (Page).title -ne 'EQUIPMENT';$i++){RightGrip}
Assert-Equal (Page).onArm 1 'Equipment opened on the worn device'
Assert-Equal (Page).title 'EQUIPMENT' 'Wrist grip reached the native Equipment tab'
foreach($label in 'Holsters','Wheels','Kits'){Assert-Equal ((Page).labels -contains $label) $true "Wrist Equipment offers $label"}
Row 'Holsters'
function Native-MarkerSetting {
    $file=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV/TTWVR.state'
    $match=[regex]::Match([IO.File]::ReadAllText($file),'(?m)^2=show ([01])\s*$')
    if(!$match.Success){throw 'The native saved numbered-marker switch is missing'}
    if($match.Groups[1].Value -eq '1'){return 'ON'}
    return 'OFF'
}
$markerSetting=Native-MarkerSetting
Assert-Equal (Page).values[4] $markerSetting 'Edit markers reads the native visibility setting'
Row 'Edit markers'
Assert-Equal ((Native-MarkerSetting) -ne $markerSetting) $true 'Wrist toggled TTR numbered marker mode'
Row 'Edit markers'
Assert-Equal (Native-MarkerSetting) $markerSetting 'Wrist restored TTR numbered marker mode'
$initial=(Page).values[3]
Row 'Previews'
Assert-Equal ((Page).values[3] -ne $initial) $true 'Wrist toggled real holster preview state'
Row 'Previews'
$lock=(Page).values[5]
Row 'Grip movement'
Assert-Equal ((Page).values[5] -ne $lock) $true 'Wrist toggled movement lock'
Row 'Grip movement'
Back
Row 'Kits'
Assert-Equal (Page).title 'EQUIPMENT KITS' 'Wrist opened the shared kit editor'
Send-XR @('head to 0 1.11 0 6 -32 0 700','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
Start-Sleep -Milliseconds 1000
Save-Eyes 'equipment-kits-wrist'|Out-Host
Park-Hands
Send-Game 'TogglePipBoy 1002'|Out-Null
Start-Sleep -Milliseconds 850
Button 7101
Button 7130
Assert-Equal (Page).onArm 0 'Full Pip-Boy owns Equipment'
Assert-Equal (Page).title 'EQUIPMENT' 'Full Pip-Boy native tab opened'
Row 'Wheels'
Assert-Equal (Page).title 'EQUIPMENT WHEELS' 'Wheel picker opens from the native page'
foreach($wheel in 'Weapon wheel','Consumable wheel'){
    Assert-Equal ((Page).labels -contains $wheel) $true "Equipment offers $wheel"
}
function Assign-Slot([string]$wheel,[string]$profile,[string]$item){
    Row $wheel
    Row $profile
    Row 'Slot 1'
    for($i=0;$i -lt 40 -and (Page).labels -notcontains $item;$i++){
        if((Page).labels -notcontains 'Inventory page'){break}
        Row 'Inventory page'
    }
    Row $item
    Assert-Equal (Page).values[0] $item "Selected owned $item in $profile"
    Row 'Save profile'
    Assert-Equal (Page).note 'Profile saved.' "Saved the $profile slots"
    Row 'Use profile'
    Assert-Equal (Page).note 'Profile active.' "Activated $profile"
    Back
}
Assign-Slot 'Weapon wheel' 'Sidearms' '10mm Pistol'
Assert-Equal (Get-Native 'player.AuxVarGetFlt "_FC.AidWheel.Active"') 0 'Weapon profile left the aid wheel on Automatic'
Assign-Slot 'Consumable wheel' 'Field kit' 'Stimpak'
Assert-Equal (Get-Native 'player.AuxVarGetFlt "_FC.WeaponWheel.Active"') 1 'Aid profile preserved Sidearms'
Back
Row 'Kits'
function Cycle-To([string]$label,[string]$value){
    $idx=[array]::IndexOf(@((Page).labels),$label)
    for($i=0;$i -lt 4 -and (Page).values[$idx] -ne $value;$i++){Row $label}
    Assert-Equal (Page).values[$idx] $value "Linked $label to $value"
}
Cycle-To 'Weapon wheel' 'Sidearms'
Cycle-To 'Consumables' 'Field kit'
Cycle-To 'Holsters' 'Diamond'
Row 'Save kit'
Assert-Equal (Page).note 'Kit saved.' 'Saved the three independent links'
Back
Row 'Wheels'
foreach($wheel in 'Weapon wheel','Consumable wheel'){Row $wheel;Row 'Automatic';Back}
Back
Row 'Kits'
Assert-Equal (Page).values[3] 'Diamond' 'The editor reopened the saved holster choice'
Row 'Apply kit'
Assert-Equal (Page).note 'Kit applied.' 'Applied both wheels and the native holster profile'
Assert-Equal (Get-Native 'player.AuxVarGetFlt "_FC.WeaponWheel.Active"') 1 'Kit reactivated the weapon profile'
Assert-Equal (Get-Native 'player.AuxVarGetFlt "_FC.AidWheel.Active"') 1 'Kit reactivated the consumables profile'
Save-Eyes 'equipment-kits-pipboy'|Out-Host
Back
Row 'Holsters'
Assert-Equal (Page).firstValue 'DIAMOND' 'Kit activated the requested native holster layout'
Assert-Equal (Page).values[4] $markerSetting 'Kit and full-size Pip-Boy preserved native marker visibility'
Send-Game 'CloseAllMenus'|Out-Null
Park-Hands
$save='FC_QA_Equip_'+[guid]::NewGuid().ToString('N')
$saveDir=if ($env:FC_QA_PROFILE_SAVES) { $env:FC_QA_PROFILE_SAVES } else { 'D:\TTWVR\MO2\profiles\FC QA City construction\saves' }
$mainSave=Join-Path $saveDir "$save.fos"
$coSave=Join-Path $saveDir "$save.nvse"
try{
    Send-Game "save $save"|Out-Null
    $deadline=[datetime]::UtcNow.AddSeconds(12)
    while([datetime]::UtcNow -lt $deadline -and !(Test-Path -LiteralPath $coSave)){Start-Sleep -Milliseconds 250}
    Assert-Equal ((Test-Path -LiteralPath $mainSave) -and (Test-Path -LiteralPath $coSave)) $true 'Wrote temporary gear test save and co-save'
    Send-Game "load $save"|Out-Null
    Start-Sleep -Seconds 6
    foreach($wheel in @(@('sc_weapons',1,0x434F),@('sc_aid',0,0x15169))){
        Send-Game $wheel[0]|Out-Null
        Start-Sleep -Milliseconds 700
        $wheelState=Get-Addon
        Assert-Equal $wheelState.openHand $wheel[1] 'Opened expected wheel after reload'
        $items=@($wheelState.previews | Where-Object { $_.form -ne 15 })
        Assert-Equal $items.Count 1 'Only the assigned inventory item has a wheel preview'
        Assert-Equal $items[0].form $wheel[2] 'Real wheel showed the configured form from the reloaded profile'
        Send-XR 'btn b press 165'
        Start-Sleep -Milliseconds 350
    }
}finally{
    foreach($path in $mainSave,$coSave){if(Test-Path -LiteralPath $path){Remove-Item -LiteralPath $path}}
}
