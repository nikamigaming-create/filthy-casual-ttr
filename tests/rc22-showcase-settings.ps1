. "$PSScriptRoot/equipment-device-input.ps1"

function Select-WornRow([string]$label) {
    $page = Page
    $row = [Array]::IndexOf(@($page.labels), $label)
    if ($row -lt 0) { throw "Missing $label on $($page.title)" }
    for ($i=0; $i -lt $page.count -and (Page).selected -ne $row; $i++) {
        Push 0 -1
    }
    Assert-Equal (Page).selected $row "Selected $label"
    Button a
}

Send-XR @('capture off','input clear','profile touch','head valid on')
Send-Game 'load FC_Arcade_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0') | Out-Null
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650',
          'hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 900
Send-XR 'trigger r .99'; Start-Sleep -Milliseconds 300
for($i=0;$i -lt 6;$i++){Grip r;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
Send-XR 'trigger r 0'; Start-Sleep -Milliseconds 500
Assert-Equal (Page).title 'GENERAL SETTINGS' 'FILTHY General opens on the worn Wrist-Boy'
Write-Output 'SHOT Native Wrist-Boy General'
Start-Sleep -Seconds 2
Select-WornRow 'Seated height'
Write-Output 'SHOT Seated height'
Start-Sleep -Seconds 2
Button b
Select-WornRow 'Controller mapping'
Write-Output 'SHOT Controller mapping'
Start-Sleep -Seconds 3
Button b
Grip l
Write-Output 'SHOT Worn Equipment'
Assert-Equal (Page).title 'EQUIPMENT' 'Worn Equipment page opens'
Start-Sleep -Seconds 2
Select-WornRow 'Holsters'
Write-Output 'SHOT Holster layouts'
Start-Sleep -Seconds 3
Button b
Select-WornRow 'Kits'
Write-Output 'SHOT Equipment kits'
Start-Sleep -Seconds 3
Button b
Select-WornRow 'Wheels'
Write-Output 'SHOT Wheel profiles'
Start-Sleep -Seconds 3
Assert-Equal (Page).onArm 1 'Wheel profiles remain on the worn Wrist-Boy'
