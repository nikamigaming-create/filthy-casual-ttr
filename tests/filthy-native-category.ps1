. "$PSScriptRoot/runtime-helpers.ps1"
$qaProcess = (Get-Content "$script:Session/state.json" -Raw | ConvertFrom-Json).pid
$ttrBase = ((Get-Process -Id $qaProcess).Modules | Where-Object ModuleName -eq 'TTWVR.dll').BaseAddress.ToInt64().ToString('X')
function Read-WornCategory {
    $state = & python "$PSScriptRoot/native-wrist-state.py" $qaProcess $ttrBase
    if ($LASTEXITCODE -ne 0) { throw 'TTR wrist selector could not be read' }
    return [int](($state -split ' ')[0])
}
function Page { Get-Content "$script:Session/wrist-settings-state.json" -Raw | ConvertFrom-Json }
function Grip {
    Send-XR 'grip r 1'; Start-Sleep -Milliseconds 190
    Send-XR 'grip r 0'; Start-Sleep -Milliseconds 450
}
Send-XR @('capture off','input clear','profile touch','head valid on')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 900
Send-XR 'trigger r .99'; Start-Sleep -Milliseconds 350
for ($i=0; $i -lt 6; ++$i) {
    Grip
    if ((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS') { break }
}
Send-XR 'trigger r 0'
Assert-Equal (Page).title 'GENERAL SETTINGS' 'FILTHY General appears on the wrist'
$general = Read-WornCategory
for ($i=0; $i -lt 7 -and (Page).title -ne 'ROBCO VOICE TERMINAL'; ++$i) { Grip }
Assert-Equal (Page).title 'ROBCO VOICE TERMINAL' 'Voice is selected in FILTHY'
Send-XR @('head to 0 1.11 0 6 -32 0 700','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
Start-Sleep -Milliseconds 1300
$voice = Read-WornCategory
Save-Eyes 'filthy-category-voice' | Out-Host
Write-Output "Native wrist category while General was visible = $general. Native wrist category while Voice was visible = $voice. TTR stock category IDs are 0, 1 and 2. DATA = 2."
Assert-Equal ($general -ge 0 -and $general -notin 0,1,2) $true 'FILTHY owns a native category distinct from all three stock categories'
Assert-Equal $voice $general 'Voice retains the same native FILTHY category'

Send-XR 'stick r 0 -.74'; Start-Sleep -Milliseconds 270; Send-XR 'stick r center'
Send-XR 'btn b press 160'; Start-Sleep -Milliseconds 360
Assert-Equal (Read-WornCategory) 3 'Navigating and pressing Back stays in FILTHY'
Send-XR @('hand l to grip -.37 .60 -.08 0 0 0 300','head to .04 1.11 .10 50 8 4 280','stick l 0 .90')
Start-Sleep -Milliseconds 1000; Send-XR 'stick l center'
Send-XR @('head to 0 1.11 0 8 -29 0 450','hand l to grip -.07 .97 -.45 -12 47 152 500','hand r to grip -.045 .96 -.28 0 -15 0 500')
Start-Sleep -Milliseconds 850
Assert-Equal (Read-WornCategory) 3 'Lowering the wrist, walking and raising it keeps FILTHY'
Send-XR 'trigger r .99'; Start-Sleep -Milliseconds 350
Grip
Assert-Equal (Read-WornCategory) 1 'Deliberate category gesture from FILTHY opens native STATS'
Grip
Assert-Equal (Read-WornCategory) 0 'Next stock gesture opens native ITEMS'
Grip
Assert-Equal (Read-WornCategory) 2 'Next stock gesture opens native DATA'
Grip
Send-XR 'trigger r 0'
Assert-Equal (Read-WornCategory) 3 'Fourth gesture reopens FILTHY'
