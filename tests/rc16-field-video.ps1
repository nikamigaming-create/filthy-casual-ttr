. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide="$script:Repo\outputs\rc16-pipboy-base"
New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casuals RC16 - Full Test\NVSE\Plugins\RobCoEyebot.dll'
$statePath="$script:Session\wrist-settings-state.json"
Remove-Item -LiteralPath $statePath -ErrorAction SilentlyContinue
function Device { try { Get-Content -LiteralPath $statePath -Raw | ConvertFrom-Json } catch {} }
function Probe { try { Get-Content "$script:Session\enclave-state.json" -Raw|ConvertFrom-Json } catch {} }
function Tap([string]$Button) { Send-XR "btn $Button press 155"; Start-Sleep -Milliseconds 430 }
function Click-Stick { Send-XR 'click r press 160'; Start-Sleep -Milliseconds 420 }
function Focus-Wrist {
    Send-XR @('head to 0 1.11 0 8 -29 0 620','hand l to grip -.07 .97 -.45 -12 47 152 850','hand r to grip -.045 .96 -.28 0 -15 0 750')
    Start-Sleep -Milliseconds 1020
    Send-XR 'hand r to grip .26 .82 -.31 5 36 9 540'; Start-Sleep -Milliseconds 740
    Click-Stick
    if(!(Device)){
        Send-XR 'hand r to grip -.045 .96 -.28 0 -15 0 430'; Start-Sleep -Milliseconds 580
        Send-XR 'trigger r .96'; Start-Sleep -Milliseconds 160; Send-XR 'trigger r 0'
        Start-Sleep -Milliseconds 600
        Send-XR 'hand r to grip .26 .82 -.31 5 36 9 540'; Start-Sleep -Milliseconds 720
        Click-Stick
    }
    Send-XR @('head to 0 1.11 0 6 -32 0 850','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 1050')
    Start-Sleep -Milliseconds 1250
    for($i=0;$i -lt 6 -and (Device).title -ne 'ROBCO SETTLEMENTS';++$i){Tap 'x'}
    Assert-Equal (Device).title 'ROBCO SETTLEMENTS' 'Opened settlement tab with the actual Wrist-Boy input'
    Assert-Equal (Device).nativeTheme 1 'Wrist screen has the locally imported native font and prompt atlas'
}
function Wait-Menu([string]$Pattern,[int]$Seconds=7) {
    $limit=[DateTime]::UtcNow.AddSeconds($Seconds)
    do {
        $page=Device
        if(@($page.labels|Where-Object {$_ -match $Pattern}).Count){return}
        Start-Sleep -Milliseconds 250
    } while([DateTime]::UtcNow -lt $limit)
    throw "Missing native choice '$Pattern' on $($page.title): $($page.labels -join ', ')"
}
function Select-Choice([string]$Pattern) {
    Wait-Menu $Pattern
    for($i=0;$i -lt 20;++$i){
        $page=Device
        if($page.labels[$page.selected] -match $Pattern){Tap 'a';return}
        Click-Stick
    }
    throw "Cannot highlight '$Pattern'"
}
function Select-From-Pages([string]$Pattern) {
    for($page=0;$page -lt 3;++$page){
        $labels=(Device).labels
        if(@($labels|Where-Object {$_ -match $Pattern}).Count){Select-Choice $Pattern;return}
        Select-Choice '^Next page$'
    }
    throw "Cannot find '$Pattern' in the original radio pages"
}
function See-World([double]$yaw=0) {
    Send-XR @("head to 0 1.11 0 $yaw -8 0 1200",'hand l to grip -.26 .76 -.28 -8 50 -8 1100','hand r to grip .20 .84 -.35 -10 52 5 1250')
    Start-Sleep -Milliseconds 1450
}
function Place-Probe([double]$yaw,[int]$rangeMs) {
    Send-XR @('grip r 1',("hand r to grip .20 .84 -.35 {0} 52 5 1450" -f $yaw),'stick r 0 .72')
    Start-Sleep -Milliseconds $rangeMs
    Send-XR 'stick r 0 0'
    Start-Sleep -Milliseconds 650
    Send-XR 'grip r 0'
    Start-Sleep -Milliseconds 900
    Assert-Equal (Probe).valid 1 'Coiled probe sets a real native world preview'
}
function Native-Stage { Get-Native 'aaaObjectPlaceingQuest.Stage' }
function Build-Wall([double]$yaw,[int]$rangeMs) {
    $target=Get-Native 'ListGetFormIndex aaaWFFortPlanItems aaaWFPlanJunkWall1'
    for($i=0;$i -lt 28 -and (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') -ne $target;++$i){
        Send-XR 'stick r 0 -1'; Start-Sleep -Milliseconds 145; Send-XR 'stick r 0 0'; Start-Sleep -Milliseconds 370
    }
    Assert-Equal (Get-Native 'aaaObjectPlaceingQuest.FormListIndex') $target 'VR stick selected the native junk wall plan'
    Place-Probe $yaw $rangeMs
    Save-Eyes 'rc16-pipboy-wall-preview'|Out-Host
    Tap 'a'; Start-Sleep -Milliseconds 1250
    Assert-Equal (Native-Stage) 5 'World probe requested native wall confirmation'
    Tap 'a';Start-Sleep -Seconds 2
    Assert-Equal ((Native-Stage) -ne 5) $true 'Native wall confirmation completed'
    Save-Eyes 'rc16-pipboy-wall-built'|Out-Host
}

Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.10 0 0 -12 0','btn a press 180')
Send-Game 'load FC_Base_Grounded_Fleet' | Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 6 -and (Get-Addon).menu;++$i){Tap 'a'}
Park-Hands
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Fleet outpost loaded'
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set GameHour to 13',
    'player.SetPos X -54000','player.SetPos Y -78820','player.SetAngle Z 0',
    'player.AddItem aaaWFPlanJunkWall1 2','player.AddItem SpareParts 800',
    'player.AddItem TMMiscWood 800','player.AddItem ScrapMetal 800',
    'set aaaWFBuildCat to 6')|Out-Null
Start-Sleep -Seconds 2
try {
    Start-Take 'base-and-troops-complete' 178
    Mark 'Open RobCo Settlements from the native Wrist-Boy'
    Focus-Wrist
    Save-Eyes 'rc16-pipboy-settlement-hub'|Out-Host
    Select-Choice '^Build and place$'
    Start-Sleep -Milliseconds 900
    Assert-Equal (Native-Stage) 2 'Choosing Build on the Wrist-Boy starts native construction'
    Start-Sleep -Milliseconds 650
    Assert-Equal (Get-Native 'GetUIFloat "HUDMainMenu/WFBuild/_on"') 0 'Native floating Forts catalog stays hidden'
    Save-Eyes 'rc16-pipboy-workshop-catalog'|Out-Host
    Mark 'Aim the coiled probe and build a wall'
    See-World
    Build-Wall -14 750
    Send-XR 'btn b press 1700';Start-Sleep -Seconds 2
    Assert-Equal (Native-Stage) 0 'Leaving Workshop returns to live gameplay'
    Send-XR @('stick l -.72 0','head to 0 1.11 0 14 -8 0 1200')
    Start-Sleep -Milliseconds 1250
    Send-XR 'stick l 0 0'
    Mark 'Open Troop Command from the same Wrist-Boy'
    Remove-Item -LiteralPath $statePath -ErrorAction SilentlyContinue
    Focus-Wrist
    Select-Choice '^Troop command$'
    Select-Choice '^Command radio$'
    Wait-Menu 'Request ground support'
    $oldTroops=Get-Native 'J3XVertibirdAIQuest.iAlphaUnits'
    Save-Eyes 'rc16-pipboy-troop-radio'|Out-Host
    Mark 'Ask the original radio to deploy a squad'
    Select-Choice 'Request ground support'
    Select-Choice '^Alpha Squad'
    $markerDeadline=[DateTime]::UtcNow.AddSeconds(8)
    while((Probe).marker -ne 1 -and [DateTime]::UtcNow -lt $markerDeadline){Start-Sleep -Milliseconds 300}
    Assert-Equal (Probe).marker 1 'Native radio deployed the ground-support preview'
    See-World
    Place-Probe 32 3000
    Mark 'Place the squad marker with the world probe'
    Tap 'a';Start-Sleep -Seconds 2
    Assert-Equal (Get-Native 'J3XVertibirdMarkerQuest.activemarker') 0 'The probe placed the original command marker'
    See-World 32
    Start-Sleep -Seconds 6
    Remove-Item -LiteralPath $statePath -ErrorAction SilentlyContinue
    Focus-Wrist
    Select-Choice '^Troop command$'
    Wait-Menu 'Assault unit' 50
    Mark 'Choose two soldiers on the Wrist-Boy'
    Save-Eyes 'rc16-pipboy-soldier-selection'|Out-Host
    Select-Choice 'Assault unit'
    Wait-Menu 'Assault unit' 12
    Select-Choice 'Assault unit'
    Wait-Menu 'Assault unit' 12
    Select-From-Pages '^Done'
    Tap 'b'; Tap 'b'
    $arrive=[DateTime]::UtcNow.AddSeconds(15)
    while((Get-Native 'J3XVertibirdAIQuest.iAlphaUnits') -lt ($oldTroops+2) -and [DateTime]::UtcNow -lt $arrive){Start-Sleep -Seconds 1}
    Assert-Equal ((Get-Native 'J3XVertibirdAIQuest.iAlphaUnits') -ge ($oldTroops+2)) $true 'Additional native Alpha soldiers were deployed'
    Mark 'Vertibird delivers the squad to the marked ground'
    Send-XR @('head to 0 1.11 0 37 -1 0 1250','hand r to grip .24 .76 -.21 4 47 8 1250')
    Start-Sleep -Seconds 4
    # Look for a deployed native actor rather than trusting the squad counter.
    $nearest=0
    for($i=0;$i -lt 18 -and !$nearest;++$i){
        try { $nearest=Get-Native 'Call (CompileScript "FCShowcaseTroop.txt")' } catch {}
        if(!$nearest){Start-Sleep -Seconds 1}
    }
    Assert-Equal ($nearest -ne 0) $true 'A live deployed soldier is near the outpost'
    $id='{0:X8}' -f ([long]$nearest -band 4294967295)
    Write-Output "Troop $id found in the live cell"
    Park-Hands
    Send-XR @('stick l -.55 0','head to 0 1.11 0 4 -1 0 1350')
    Start-Sleep -Milliseconds 2400
    Send-XR 'stick l 0 0'
    Save-Eyes 'rc16-pipboy-ground-squad-start'|Out-Host
    Send-XR 'head to 0 1.11 0 88 -1 0 3900'
    Start-Sleep -Seconds 5
    Save-Eyes 'rc16-pipboy-ground-squad-east'|Out-Host
    Send-XR 'head to 0 1.11 0 -70 -1 0 5800'
    Start-Sleep -Seconds 7
    Save-Eyes 'rc16-pipboy-troops-on-site'|Out-Host
    Start-Sleep -Seconds 3
    Send-Game @('player.SetGhost 0','save "FC_RC16_Base_And_Squad"')|Out-Null
    Finish-Take
} finally {Stop-Take}
