. "$PSScriptRoot/runtime-helpers.ps1"
$gameId=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
$ttr=((Get-Process -Id $gameId).Modules|Where-Object ModuleName -eq 'TTWVR.dll').BaseAddress.ToInt64().ToString('X')
function Page {
    try {
        $view=Get-Content "$script:Session/wrist-settings-state.json" -Raw|ConvertFrom-Json
        if($view.pid -eq $gameId){return $view}
    } catch {}
}
function Grip([string]$hand){
    Send-XR "grip $hand 1"; Start-Sleep -Milliseconds 190
    Send-XR "grip $hand 0"; Start-Sleep -Milliseconds 370
}
function Push([int]$x,[int]$y){
    Send-XR "stick r $x $y"; Start-Sleep -Milliseconds 160
    Send-XR 'stick r center'; Start-Sleep -Milliseconds 260
}
function Button([string]$button){
    Send-XR "btn $button press 170"; Start-Sleep -Milliseconds 450
}
function Category {
    Send-XR 'trigger r .99';Start-Sleep -Milliseconds 280
    Grip r
    Send-XR 'trigger r 0';Start-Sleep -Milliseconds 450
}
function Check-Page([int]$arm){
    $name=if($arm){'Wrist-Boy'}else{'Full Pip-Boy'}
    Assert-Equal (Page).onArm $arm "$name owns its surface"
    Assert-Equal (Page).title 'GENERAL SETTINGS' "$name opens General"
    $initial=[int](Page).selected
    Push 0 -1
    Assert-Equal (Page).selected ($initial+1) "$name right stick down advances one row"
    Push 0 1
    Assert-Equal (Page).selected $initial "$name right stick up returns one row"
    $target=[array]::IndexOf(@((Page).labels),'Hands and movement')
    if($target -lt 0){throw 'Hands and movement row missing'}
    for($i=0;$i -lt 8 -and (Page).selected -ne $target;$i++){Push 0 -1}
    Assert-Equal (Page).selected $target "$name highlights Hands and movement"
    Button a
    Assert-Equal (Page).title 'HANDS AND MOVEMENT' "$name A opens the highlighted submenu"
    Push 0 -1
    Button a
    Assert-Equal (Page).title 'MOVEMENT ZONES' "$name A enters Movement zones"
    Save-Eyes "controller-navigation-$arm" | Out-Host
    Button b
    Assert-Equal (Page).title 'HANDS AND MOVEMENT' "$name B returns one level"
    $row=[array]::IndexOf(@((Page).labels),'Crash strength')
    if($row -lt 0){throw 'Arcade crash strength missing'}
    for($i=0;$i -lt 3 -and (Page).selected -ne $row;$i++){Push 0 -1}
    $before=(Page).values[$row]
    $direction=if($before -eq 'INSANE'){-1}else{1}
    Push $direction 0
    Assert-Equal ((Page).values[$row] -ne $before) $true "$name stick adjusts crash strength"
    Push (-$direction) 0
    Assert-Equal (Page).values[$row] $before "$name restores crash strength"
    Button b
    Assert-Equal (Page).title 'GENERAL SETTINGS' "$name B returns to General"
    $target=[array]::IndexOf(@((Page).labels),'Controller mapping')
    for($i=0;$i -lt 8 -and (Page).selected -ne $target;$i++){Push 0 1}
    Assert-Equal (Page).selected $target "$name highlights controller mapping"
    Button a
    Assert-Equal ((Page).title -like 'CONTROLS / SLOT *') $true "$name opens controller mapping"
    Button b
    Assert-Equal (Page).title 'GENERAL SETTINGS' "$name exits the editor through B"
    Push 0 -1
    Assert-Equal (Page).selected 1 "$name restores stick navigation after closing the editor"
}
Send-XR @('capture off','input clear','profile touch','head valid on')
Start-Sleep -Seconds 8
Send-Game 'load FC_Arcade_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 350
for($i=0;$i -lt 6;$i++){Grip r;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 350
Check-Page 1
Grip l
Assert-Equal (Page).title 'EQUIPMENT' 'Left grip reaches the previous installed wrist tab'
Button a
Assert-Equal (Page).title 'HOLSTER PROFILES' 'Equipment opens its actual holster profile'
Button b
Assert-Equal (Page).title 'EQUIPMENT' 'Back from holster profiles opens Equipment'
Grip r
Assert-Equal (Page).title 'GENERAL SETTINGS' 'Right grip wraps forward to General'
Grip r
Button a
Start-Sleep -Seconds 1
Button b
Start-Sleep -Milliseconds 350
function Eye { Get-Content "$script:Session/eyebot-arm-state.json" -Raw|ConvertFrom-Json }
Assert-Equal (Eye).state 2 'B parks the deployed Eyebot'
function Native-Device([string]$expression) {
    Get-Native ('Call ({{ref robotRef}} => robotRef.{0}) (GetFormFromMod "RobCo Eyebot.esp" "000802")' -f $expression)
}
function Down([int]$count){for($i=0;$i -lt $count;$i++){Push 0 -1}}
function Up([int]$count){for($i=0;$i -lt $count;$i++){Push 0 1}}
function QA-Json([string]$name){Get-Content (Join-Path $script:Session $name) -Raw | ConvertFrom-Json}
Assert-Equal (Eye).pid $gameId 'Eyebot telemetry belongs to this run'
$snap=Join-Path $script:Session 'eyebot-native-snapshot.json'
$previous=(Get-Item $snap -ErrorAction SilentlyContinue).LastWriteTimeUtc
Down 2
Button a
Start-Sleep -Milliseconds 650
Assert-Equal ((Get-Item $snap).LastWriteTimeUtc -gt $previous -and (QA-Json 'eyebot-native-snapshot.json').rendered) $true 'Take a Snap renders a fresh frame from the lens'
Down 4
Button a
Assert-Equal (Eye).state 1 'Fly / Aim leaves parked mode after Snap'
$before=Native-Device 'GetAngle Z'
Send-XR 'stick r 1 0'
Start-Sleep -Milliseconds 520
Send-XR 'stick r center'
$after=Native-Device 'GetAngle Z'
Assert-Equal ([Math]::Abs($after-$before) -gt 3) $true 'Right stick turns the physical Eyebot after Snap'
Button b
Down 1
Button a
Assert-Equal (Eye).state 0 'Stow after Snap'
Assert-Equal (Native-Device 'GetDisabled') 1 'Robot reference is disabled by Stow'
Button a
Start-Sleep -Milliseconds 650
Assert-Equal (Eye).state 1 'A redeploys from the stowed page'
Button a
Assert-Equal (Eye).state 2 'A parks the redeployed Eyebot'
Down 3
Button a
Assert-Equal (Eye).state 3 'Record starts a real take'
Start-Sleep -Milliseconds 900
Up 3
Button a
Assert-Equal (Eye).state 4 'Recall finishes the take'
$clips=Join-Path $script:Session 'eyebot-library'
$exportStart=[datetime]::UtcNow
Down 4
Button a
$until=[datetime]::UtcNow.AddSeconds(55)
do {Start-Sleep -Milliseconds 350} while((Eye).state -ne 4 -and [datetime]::UtcNow -lt $until)
$clip=@(Get-ChildItem $clips -Filter *.mp4 | Where-Object LastWriteTimeUtc -gt $exportStart)
Assert-Equal $clip.Count 1 'Save MP4 creates exactly one new clip'
$export=QA-Json 'eyebot-export-status.json'
Assert-Equal ($export.status -eq 0 -and $export.frames -ge 2 -and $export.restoredFrames -eq $export.frames) $true 'Export rendered and restored every frame'
Down 1
Button a
Assert-Equal (Eye).library 1 'Clips opens after saving'
Button a
Up 1
Button a
Down 2
Button a
Button b
Assert-Equal ((Eye).library -eq 1 -and (Test-Path -LiteralPath $clip[0].FullName)) $true 'B cancels trash and keeps the clip'
Assert-Equal ((Get-ChildItem $clips -Filter *.mp4 | Sort-Object Name -Descending | Select-Object -First 1).FullName) $clip[0].FullName 'Only the current test clip is selected for removal'
Button a
Button a
Assert-Equal (Test-Path -LiteralPath $clip[0].FullName) $false 'Confirm trash removes this test clip'
Button b
Assert-Equal (Eye).state 2 'Removing the saved take returns to parked controls'

for($i=0;$i -lt 5;$i++){Push 0 -1}
Button a
Assert-Equal (Eye).library 1 'Stick scroll and A open the Eyebot clips list'
Button b
Assert-Equal (Eye).library 0 'B returns from clips to Eyebot actions'
Grip r
Assert-Equal (Page).title 'ROBCO VOICE TERMINAL' 'Right grip opens Voice'
Button b
Assert-Equal (Page).title 'GENERAL SETTINGS' 'Voice Back returns to General'
Assert-Equal ((& python "$PSScriptRoot/native-wrist-state.py" $gameId $ttr) -split ' ')[0] '3' 'Worn category stays FILTHY'
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 280;Grip r;Send-XR 'trigger r 0'
Park-Hands
Send-Game 'TogglePipBoy 1002'|Out-Null
Start-Sleep -Milliseconds 850
for($i=0;$i -lt 3 -and (Get-Native 'GetActiveMenuMode') -ne 1023;$i++){Category}
Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'Stock full-size Data opens'
Category
Start-Sleep -Milliseconds 550
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Controller enters full-size FILTHY'
Check-Page 0
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Full-size navigation stays in FILTHY'
