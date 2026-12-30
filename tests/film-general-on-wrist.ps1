param([switch]$Tutorial)
. "$PSScriptRoot/runtime-helpers.ps1"
function Page { Get-Content -Raw "$script:Session/wrist-settings-state.json" | ConvertFrom-Json }
function Grip {
    Send-XR 'grip r 1'; Start-Sleep -Milliseconds 180
    Send-XR 'grip r 0'; Start-Sleep -Milliseconds 400
}
function Highlight([string]$label) {
    $page = Page
    $row = [Array]::IndexOf(@($page.labels), $label)
    if ($row -lt 0) { throw "Missing $label on $($page.title)" }
    for ($i=0; $i -lt $page.count -and (Page).selected -ne $row; ++$i) {
        Send-XR 'click r press 155'; Start-Sleep -Milliseconds 350
    }
    Assert-Equal (Page).selected $row "Selected $label"
}
function Select-Setting([string]$label) {
    Highlight $label
    Send-XR 'btn a press 160'; Start-Sleep -Milliseconds 500
}
function Back {
    Send-XR 'btn b press 160'; Start-Sleep -Milliseconds 450
}
function Adjust([int]$direction) {
    Send-XR "stick r $direction 0"; Start-Sleep -Milliseconds 170
    Send-XR 'stick r 0 0'; Start-Sleep -Milliseconds 350
}
Send-XR @('capture off','input clear','profile touch','head valid on','head pose 0 1.11 0 8 -29 0')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
Send-XR @('hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Send-XR 'trigger r .99'; Start-Sleep -Milliseconds 420
for ($i=0; $i -lt 6; ++$i) { Grip; if ((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break} }
Send-XR 'trigger r 0'
Assert-Equal (Page).title 'GENERAL SETTINGS' 'General opened on the native wrist'
Send-XR @('head to 0 1.11 0 6 -32 0 700','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
Start-Sleep -Milliseconds 1250
if($Tutorial) {
    if(!(Get-Addon).tutorial.enabled){Select-Setting 'Weapon tutorial'}
    Assert-Equal (Get-Addon).tutorial.enabled $true 'Enabled the weapon tutorial from the worn General page'
    Park-Hands
    return
}
$prior=(Get-Addon).manualReload
Select-Setting 'Reload mode'
Assert-Equal (Get-Addon).manualReload (!$prior) 'Wrist changes reload mode'
Select-Setting 'Reload mode'
Select-Setting 'Seated height'
Start-Sleep -Seconds 2
Back
Select-Setting 'Sprint'
Highlight 'AP drain'
$original=(Get-Addon).sprint.apPerSecond
Adjust 1
Assert-Equal ((Get-Addon).sprint.apPerSecond -gt $original) $true 'Native wrist adjustment increases sprint AP drain'
Start-Sleep -Seconds 1
Adjust -1
Assert-Equal (Get-Addon).sprint.apPerSecond $original 'Native wrist adjustment restores sprint AP drain'
Back
Select-Setting 'Hands and movement'
Select-Setting 'Movement zones'
Start-Sleep -Seconds 2
Back
Back
Select-Setting 'Controller mapping'
Start-Sleep -Seconds 2
Assert-Equal (Page).onArm 1 'Controller editor is on the wrist'
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'The wrist settings keep gameplay live'
