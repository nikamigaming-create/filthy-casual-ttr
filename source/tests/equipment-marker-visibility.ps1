. "$PSScriptRoot/runtime-helpers.ps1"
function Page { Get-Content -LiteralPath "$script:Session/wrist-settings-state.json" -Raw|ConvertFrom-Json }
$liveGamePid=(Get-Content -LiteralPath "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
function Holsters {
    $file=Join-Path $script:Session 'physical-workshop.json'
    $after=[DateTime]::UtcNow
    $until=$after.AddSeconds(4)
    do{
        try{
            if((Get-Item -LiteralPath $file -ErrorAction Stop).LastWriteTimeUtc -ge $after){
                $data=Get-Content -LiteralPath $file -Raw -ErrorAction Stop|ConvertFrom-Json -ErrorAction Stop
                if($data.pid -eq $liveGamePid -and $null -ne $data.nativeSlotsEnabled){return $data}
            }
        }catch {
            # The QA writer may be between opening and closing the JSON file.
        }
        Start-Sleep -Milliseconds 80
    }while([DateTime]::UtcNow -lt $until)
    throw "No fresh native slot report from Fallout PID $liveGamePid"
}
function Button([int]$id){
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id)|Out-Null
    Start-Sleep -Milliseconds 270
}
function Row([string]$label){
    $p=Page;$row=[array]::IndexOf(@($p.labels),$label)
    if($row -lt 0){throw "Missing '$label' on $($p.title)"}
    for($i=0;$i -lt 10;$i++){
        $p=Page
        $first=[Math]::Max(0,[Math]::Min([int]$p.selected-2,[int]$p.count-5))
        if($first -le $row -and $row -lt $first+5){Button (7120+$row-$first);return}
        if($row -lt $first){Button 7117}else{Button 7118}
    }
    throw "Could not reach row $label"
}
function Clear-ControllerNotice{
    for($i=0;$i -lt 5 -and (Get-Native 'GetActiveMenuMode') -eq 1001;$i++){
        $path=Join-Path $script:Session 'equipment-native-popup.txt'
        $expr='WriteStringToFile "'+$path.Replace('\','/')+'" 0 "%z" (GetUIString "MessageMenu/NOGLOW_BRANCH/MM_MainRect/MM_MessageText/string")'
        if((Get-Native $expr) -ne 1 -or (Get-Content -LiteralPath $path -Raw) -notmatch '^Turn off 360 Controller'){throw 'Unexpected popup in the equipment fixture'}
        Send-Game 'MenuTapKey 28'|Out-Null;Start-Sleep -Milliseconds 400
    }
}
Send-XR @('capture off','input clear','profile touch','head valid on','head pose 0 1.1 0 0 -25 0')
Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null;Start-Sleep -Seconds 7
Clear-ControllerNotice
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null;Park-Hands
Assert-Equal (Holsters).nativeSlotsEnabled 165 'TTR loaded four active and four disabled numbered slots'
Send-Game 'TogglePipBoy 1002'|Out-Null;Start-Sleep -Milliseconds 800
Button 7101;Button 7130
Row 'Holsters'
Assert-Equal (Page).values[4] 'OFF' 'Pip-Boy reads the native editor setting'
Row 'Edit markers'
Assert-Equal (Holsters).nativeMarkersShown 1 'Native marker edit enabled'
Row 'Edit markers'
Assert-Equal (Holsters).nativeMarkersShown 0 'Native marker edit disabled'
Button 7116
Row 'Kits'
Row 'Holsters'
Assert-Equal (Page).values[3] 'Diamond' 'New kit links a fresh Diamond layout'
Row 'Save kit';Row 'Apply kit'
Assert-Equal (Page).note 'Kit applied.' 'Applied actual kit'
Assert-Equal (Holsters).nativeSlotsEnabled 165 'Starter left each physical holster in its original enabled state'
Assert-Equal (Holsters).nativeMarkersShown 0 'Applying kit left native edit mode off'
Send-Game 'CloseAllMenus'|Out-Null
Send-Game 'load SC_QA_fixture'|Out-Null;Start-Sleep -Seconds 6
Clear-ControllerNotice
Park-Hands
Send-Game @('set timescale to 0','player.MoveTo 0010A47F 0 -45 0','player.SetAngle Z 0')|Out-Null
Send-XR @('hand l grip pose -0.13 0.81 -0.39 78.74 13.11 -130.72','hand r grip pose .3 .6 -.1 0 0 0')
$book='{0:X8}' -f [uint32](Get-Addon).book.form
Send-Game @("player.EquipItem $book",'player.SetWeaponOut 1')|Out-Null;Start-Sleep -Seconds 3
Assert-Equal (Get-Addon).book.active $true 'Real manual at the filmed reading pose'
$beforeTurns=Holsters
foreach($page in 1..5){
    Send-XR 'trigger r 1';Start-Sleep -Milliseconds 540;Send-XR 'trigger r 0';Start-Sleep -Milliseconds 180
    Assert-Equal (Get-Addon).book.page $page "Page $page changed"
}
$afterTurns=Holsters
Assert-Equal $afterTurns.nativeMarkersShown 0 'Native marker visibility stayed off through page turns'
Save-Eyes 'equipment-markers-book'|Out-Host
@{pid=$liveGamePid;beforeTurns=$beforeTurns;afterTurns=$afterTurns;afterCapture=(Holsters)}|ConvertTo-Json -Depth 5|Set-Content -LiteralPath "$script:Repo/evidence/equipment-markers-native.json"
& python "$PSScriptRoot/check-book-markers.py" "$script:Repo/evidence/equipment-markers-book_left.png" "$script:Repo/evidence/equipment-markers-book_right.png"
if($LASTEXITCODE -ne 0){throw 'Numbered purple markers remained visible at the book'}
Assert-Equal $afterTurns.nativeDragHands 0 'Reading did not start a native slot drag'
Assert-Equal $afterTurns.nativePublishedNumbers 0 'TTR published no visible holster numbers during reading'
