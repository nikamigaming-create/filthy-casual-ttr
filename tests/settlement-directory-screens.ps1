param([switch]$FreeBuilding,[switch]$Catalog)
. "$PSScriptRoot\runtime-helpers.ps1"
$pageFile="$script:Session\wrist-settings-state.json"
$runStart=[datetime]::UtcNow
function Page {
    if((Test-Path -LiteralPath $pageFile) -and (Get-Item -LiteralPath $pageFile).LastWriteTimeUtc -gt $runStart){
        try {Get-Content -Raw -LiteralPath $pageFile | ConvertFrom-Json}catch{}
    }
}
function DeviceButton([int]$id){
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id)|Out-Null
    Start-Sleep -Milliseconds 180
}
function GripRight {
    Send-XR 'grip r 1';Start-Sleep -Milliseconds 190
    Send-XR 'grip r 0';Start-Sleep -Milliseconds 420
}
function Select-CatalogRow([int]$row,[int]$onArm) {
    $page=Page
    if($onArm){
        $steps=($row-$page.selected+$page.count)%$page.count
        for($i=0;$i -lt $steps;$i++){Send-XR 'click r press 165';Start-Sleep -Milliseconds 275}
        Send-XR 'btn a press 170';Start-Sleep -Milliseconds 350
    }else{
        $first=[Math]::Max(0,[Math]::Min([int]$page.selected-2,[Math]::Max(0,$page.count-5)))
        if($row -lt $first -or $row -ge $first+5){
            DeviceButton $(if($row -lt $first){7117}else{7118})
            $first=[Math]::Max(0,[Math]::Min([int](Page).selected-2,[Math]::Max(0,$page.count-5)))
        }
        DeviceButton (7120+$row-$first)
    }
}
function Test-CatalogDevice([int]$onArm){
    $row=[array]::IndexOf(@((Page).labels),'Browse pieces')
    Assert-Equal ($row -ge 0) $true 'Build home offers the piece catalog'
    Select-CatalogRow $row $onArm
    Assert-Equal (Page).title 'BUILD CATALOG' 'Catalog opens on the selected device'
    Assert-Equal (Page).onArm $onArm 'Correct device owns the catalog'
    $orig=Get-Native 'aaaObjectPlaceingQuest.FormList'
    Select-CatalogRow 1 $onArm
    Assert-Equal ((Get-Native 'aaaObjectPlaceingQuest.FormList') -ne $orig) $true 'Next category selects a different native list'
    Select-CatalogRow 0 $onArm
    Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormList') $orig 'Previous category restores the original list'
    $index=[int](Get-Native 'aaaObjectPlaceingQuest.FormListCount')
    $choice=$index
    $count=$index+1
    while($count -gt 5){
        $width=[int][Math]::Ceiling($count/5)
        $group=[int][Math]::Floor($choice/$width)
        $count=[Math]::Min($width,$count-$group*$width)
        if($count -eq 1){$choice=$group;break}
        Select-CatalogRow (2+$group) $onArm
        $choice-=$group*$width
    }
    Assert-Equal ((Page).labels[2+$choice] -notmatch '^Piece \d+$') $true 'Chosen entry shows its actual item name'
    if($onArm){
        Send-XR @('head to 0 1.11 0 6 -32 0 700','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
        Start-Sleep -Milliseconds 1000
    }
    Save-Eyes $(if($onArm){'build-catalog-wrist'}else{'build-catalog-pipboy'})|Out-Host
    Select-CatalogRow (2+$choice) $onArm
    Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $index 'Last piece in a category is selectable through the device'
    Assert-Equal ((Page).note -like 'Preview selected*') $true 'Device acknowledged the chosen preview'
    $baseList=if($onArm){'aaaCampingToolsForm'}else{'aaaWFAllPreviews'}
    $expected=Get-Native "ListGetNthForm $baseList $index"
    if(!$onArm){Send-Game 'CloseAllMenus'|Out-Null}
    Start-Sleep -Milliseconds 900
    Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.ActiveMarkerTemp') $expected 'Native world preview matches the selected catalog piece'
}
function FreeToggle([int]$onArm){
    $row=[array]::IndexOf(@((Page).labels),'Free building')
    Assert-Equal ($row -ge 0) $true 'Native Build page offers free building'
    if($onArm){
        for($i=0;$i -lt $row;++$i){Send-XR 'click r press 165';Start-Sleep -Milliseconds 380}
        $press={Send-XR 'btn a press 170';Start-Sleep -Milliseconds 450}
    }else{
        $first=0
        if($row -ge 5){
            DeviceButton 7118
            $page=Page
            $first=[Math]::Max(0,[Math]::Min([int]$page.selected-2,[int]$page.count-5))
        }
        Assert-Equal (($row-$first) -in (0..4)) $true 'Full Pip-Boy scrolls the requested row into view'
        $press={DeviceButton (7120+$row-$first)}
    }
    $before=Get-Native 'FCCityFreeBuilding'
    &$press
    Assert-Equal (Get-Native 'FCCityFreeBuilding') (1-$before) 'Native device toggles the saved preference'
    if($onArm){
        Send-XR @('head to 0 1.11 0 6 -32 0 700','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
        Start-Sleep -Milliseconds 1000
    }
    Save-Eyes $(if($onArm){'free-build-wrist'}else{'free-build-pipboy'})|Out-Host
    &$press
    Assert-Equal (Get-Native 'FCCityFreeBuilding') $before 'Same native control can restore the preference'
}
function Who([int]$onArm){
    $directory=[array]::IndexOf(@((Page).labels),"Who's Who")
    Assert-Equal ($directory -ge 0) $true 'Workshop contains Who''s Who'
    if($onArm){
        for($i=0;$i -lt $directory;++$i){
            Send-XR 'click r press 165';Start-Sleep -Milliseconds 380
        }
        Send-XR 'btn a press 170';Start-Sleep -Milliseconds 420
    }else{DeviceButton (7120+$directory)}
    Assert-Equal (Page).title "WHO'S WHO" 'Native directory is visible'
    Assert-Equal (Page).onArm $onArm 'Correct physical display owns the page'
    Assert-Equal ((Page).labels[0]) 'Mojave groups' 'Mojave shortlist is available'
    if($onArm){Send-XR 'btn a press 170';Start-Sleep -Milliseconds 380}else{DeviceButton 7120}
    $target=Get-Native 'ListGetFormIndex FCCompanyMojave KingsFaction'
    $size=Get-Native 'ListGetCount FCCompanyMojave'
    Assert-Equal ($target -ge 0) $true 'Mojave shortlist includes the Kings'
    $first=0
    while($size -gt 0){
        $width=if($size -le 5){1}else{[int][Math]::Ceiling($size/5)}
        $row=[int][Math]::Floor(($target-$first)/$width)
        if($onArm){
            for($i=0;$i -lt $row;++$i){
                Send-XR 'click r press 165';Start-Sleep -Milliseconds 320
            }
            Send-XR 'btn a press 170';Start-Sleep -Milliseconds 380
        }else{DeviceButton (7120+$row)}
        if($width -eq 1){break}
        $size=[Math]::Min($width,$size-$width*$row)
        $first+=$row*$width
    }
    Assert-Equal ((Page).title -like '*Kings*') $true 'Selected the Kings in the directory'
    Assert-Equal ((Page).labels -contains 'Compare factions') $true 'Player can inspect relationships'
    Assert-Equal ((Page).labels -contains 'Recruit to fort') $true 'Recruitment uses the same page'
    if($onArm){
        Send-XR @('head to 0 1.11 0 6 -32 0 700','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
        Start-Sleep -Milliseconds 1000
    }
    Save-Eyes $(if($onArm){'company-kings-wrist'}else{'company-kings-pipboy'})|Out-Host
}
Send-XR @('capture off','input clear','profile touch','head valid on','head pose 0 1.11 0 8 -29 0')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 9 -and (Get-Native 'GetActiveMenuMode') -eq 1001;++$i){Send-Game 'MenuTapKey 28'|Out-Null;Start-Sleep -Milliseconds 450}
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
if($Catalog){Assert-Equal ((Get-Native '(CompileScript "FilthyCasual/Forts/BrowsePieces.txt")') -ne 0) $true 'Catalog GECK script compiles'}
Start-Sleep -Milliseconds 700
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 930
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 450
for($i=0;$i -lt 5;++$i){GripRight;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 500
for($i=0;$i -lt 7 -and (Page).title -ne 'ROBCO SETTLEMENTS';++$i){GripRight}
Assert-Equal (Page).onArm 1 'Native worn display opened the Workshop'
if($Catalog){Test-CatalogDevice 1}elseif($FreeBuilding){FreeToggle 1}else{Who 1}
Park-Hands
if($Catalog){
    Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null;Start-Sleep -Seconds 7
    Send-Game 'CloseAllMenus'|Out-Null
    Assert-Equal (Get-Native 'Call (CompileScript "FilthyCasual/City/FreeMode.txt") 1') 1 'Full Pip-Boy test uses the free catalog'
}
Send-Game 'TogglePipBoy 1002'|Out-Null
Start-Sleep -Milliseconds 900
DeviceButton 7101
DeviceButton 7129
if($Catalog){Test-CatalogDevice 0}elseif($FreeBuilding){FreeToggle 0}else{Who 0}
