param([switch]$ArmOnly)
. "$PSScriptRoot/runtime-helpers.ps1"
$screenFile=Join-Path $script:Session 'wrist-settings-state.json'
function Page { Get-Content -LiteralPath $screenFile -Raw | ConvertFrom-Json }
function ClickTile([int]$id){Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id)|Out-Null; Start-Sleep -Milliseconds 215}
function Grip([string]$hand='r'){Send-XR "grip $hand 1";Start-Sleep -Milliseconds 190;Send-XR "grip $hand 0";Start-Sleep -Milliseconds 350}
function WristUp {Send-XR @('head to 0 1.11 0 8 -29 0 375','hand l to grip -.07 .97 -.45 -12 47 152 450','hand r to grip -.045 .96 -.28 0 -15 0 450');Start-Sleep -Milliseconds 670}
function NativeArm {
    $raw=& python "$PSScriptRoot/native-wrist-state.py" $gamePid $ttrBase
    if($LASTEXITCODE){throw 'Could not inspect native wrist state'}
    return @($raw -split ' ')
}
function Verify([string]$title){
    $owner=if($full){2}else{1}
    $trace=@(Get-Content "$script:Session/filthy-focus.csv" | Where-Object { $_.StartsWith("$gamePid,") } | ForEach-Object { ,($_ -split ',') })
    $latest=$trace[-1]
    Assert-Equal ([int]$latest[2]) $owner "$title retained logical category ownership"
    Assert-Equal ([int]$latest[5]) 1 "$title retained open FILTHY page"
    if($ownerSince){
        $escapes=@($trace|Where-Object { [int64]$_[1] -ge $ownerSince -and [int]$_[2] -ne $owner })
        Assert-Equal $escapes.Count 0 "$title had no transient stock category frames"
    }
    if($full){
        Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 "$title retained full Pip-Boy host"
        Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/NVVR_PipboyTabs/FC_TabFilthy/_selected"') 1 "$title kept FILTHY selected"
        Assert-Equal (Get-Native 'GetUIFloat "MapMenu/GLOW_BRANCH/NVVR_PipboyTabs/NVVR_TabData/_selected"') 0 "$title left stock Data unselected"
    }else{
        Assert-Equal (Get-Native 'GetActiveMenuMode') 0 "$title retained world view"
    }
    $live=NativeArm
    Assert-Equal $live[1] $original[1] "$title kept native wrist DATA subpage"
    Assert-Equal $live[2] $original[2] "$title kept native DATA activation counter"
    Assert-Equal $live[3] $original[3] "$title kept native map request"
}
function Sensors {
    foreach($hand in 'r','l'){
        foreach($sensor in 'index','primary','secondary','stick'){Send-XR "touch $hand $sensor on";Start-Sleep -Milliseconds 75;Send-XR "touch $hand $sensor off"}
        Send-XR "thumbrest $hand on";Start-Sleep -Milliseconds 80;Send-XR "thumbrest $hand off"
    }
}
function Navigate {
    foreach($pair in @('0 -.76','.78 0','0 .75','-.8 0')){Send-XR "stick r $pair";Start-Sleep -Milliseconds 240;Send-XR 'stick r center';Start-Sleep -Milliseconds 100}
}
Send-XR @('capture off','input clear','profile touch','head valid on','head pose 0 1.11 0 8 -29 0')
Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null;Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
$gamePid=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
$ttrBase=((Get-Process -Id $gamePid).Modules|Where-Object ModuleName -eq 'TTWVR.dll'|Select-Object -First 1).BaseAddress.ToInt64().ToString('X')
$full=$true
if(!$ArmOnly){
WristUp
Send-Game 'TogglePipBoy 1002'|Out-Null;Start-Sleep -Milliseconds 850
Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 380';Start-Sleep -Milliseconds 480
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 310
for($i=0;$i -lt 4 -and (Get-Native 'GetActiveMenuMode') -ne 1023;$i++){Grip}
Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'Native category gesture reached DATA'
Grip;Send-XR 'trigger r 0';Start-Sleep -Milliseconds 390
$original=NativeArm
$ownerSince=[int64]((Get-Content "$script:Session/filthy-focus.csv" -Tail 1) -split ',')[1]
Verify 'Full entry over DATA'
Send-XR 'btn b press 170';Start-Sleep -Milliseconds 400
Verify 'Back at full General root'
foreach($tab in 'General','Eyebot','Voice','Pool','Workshop','Equipment'){
    $row=[array]::IndexOf(@('General','Eyebot','Voice','Pool','Workshop','Equipment'),$tab)
    $tree="MapMenu/GLOW_BRANCH/RobCoEyebotWrist/FilthyPages/$tab"
    if((Get-Native "GetUIFloat `"$tree/visible`"") -ne 1){continue}
    ClickTile (7125+$row)
    Assert-Equal (Get-Native "GetUIFloat `"$tree/_selected`"") 1 "Opened $tab"
    if($tab -eq 'General' -or $tab -eq 'Equipment' -or $tab -eq 'Workshop'){
        $tile=if($tab -eq 'Equipment'){7120}else{7121}
        ClickTile $tile
        Verify "Opened a nested $tab row"
        Send-XR 'btn b press 150';Start-Sleep -Milliseconds 340
        Verify "Back from a nested $tab row"
    }
    Send-XR @('head to .03 1.1 .09 -38 7 0 320','stick l .25 .78');Start-Sleep -Milliseconds 460
    Send-XR @('head to -.02 1.12 -.06 27 -28 4 320','stick l center');Sensors;Navigate
    Verify "Full $tab motion"
    Send-XR 'btn b press 150';Start-Sleep -Milliseconds 310
    Verify "Back from full $tab"
    Assert-Equal (Get-Native "GetUIFloat `"$tree/_selected`"") 1 "$tab stays selected after Back"
}
Save-Eyes 'filthy-focus-full'|Out-Host
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 300;Grip;Send-XR 'trigger r 0'
Assert-Equal (Get-Native 'GetActiveMenuMode') 1003 'Deliberate full category gesture reaches Stats'
}
Send-Game 'CloseAllMenus'|Out-Null;Start-Sleep -Milliseconds 550
$full=$false;WristUp
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 300
for($i=0;$i -lt 5;$i++){Grip;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 390
Assert-Equal (Page).onArm 1 'Wrist General active'
$original=NativeArm
$ownerSince=[int64]((Get-Content "$script:Session/filthy-focus.csv" -Tail 1) -split ',')[1]
Verify 'Arm entry'
$x=Get-Native 'player.GetPos X';$y=Get-Native 'player.GetPos Y'
Send-XR @('hand l to grip -.37 .60 -.08 0 0 0 300','head to .04 1.11 .10 50 8 4 280','stick l 0 .90');Start-Sleep -Milliseconds 1300
Send-XR 'stick l center';WristUp
$delta=[math]::Abs((Get-Native 'player.GetPos X')-$x)+[math]::Abs((Get-Native 'player.GetPos Y')-$y)
Assert-Equal ($delta -gt 1) $true 'Locomotion actually displaced the player'
Verify 'Walking away and raising the wrist';Sensors;Navigate;Verify 'Arm sensors and stick'
Send-XR 'btn b press 150';Start-Sleep -Milliseconds 350
foreach($i in 1..6){
    Grip;Verify "Arm grip page $i"
    $tabNow=[int]((Get-Content "$script:Session/filthy-focus.csv" -Tail 1) -split ',')[3]
    if($tabNow -eq $lastTab){throw "Right grip did not advance from subpage $lastTab"};$lastTab=$tabNow
    Send-XR 'trigger r .86';Start-Sleep -Milliseconds 200
    Verify "Arm trigger down on subpage $tabNow"
    Send-XR 'trigger r 0';Start-Sleep -Milliseconds 330
    Verify "Arm trigger up on subpage $tabNow"
    Send-XR 'btn b press 170';Start-Sleep -Milliseconds 320
    Verify "Arm trigger and Back page $i"
}
Send-XR @('head to 0 1.11 0 6 -32 0 500','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 650','hand r to grip .28 .73 -.23 0 -25 0 450');Start-Sleep -Milliseconds 720
Save-Eyes 'filthy-focus-wrist'|Out-Host
WristUp
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 400;Grip;Send-XR 'trigger r 0'
Assert-Equal (NativeArm)[0] '1' 'Deliberate wrist category gesture reaches Stats'
