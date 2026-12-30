. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -5 0','btn a press 180')
Send-Game @('load SC_QA_scope_autosave')|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.SetGhost 1','set GameHour to 12','player.SetPos X -72500','player.SetPos Y 2000','player.SetAngle Z 0')|Out-Null
$car=Get-Native 'player.PlaceAtMe (GetFormFromMod "UmDrivingVIIIb.esp" "00D802") 1 300 0'
$carRef='(StringToRef "'+('{0:X8}' -f [int]$car)+'")'
Get-Native ('player.AuxiliaryVariableSetRef "*FCGlassProbe" '+$carRef)|Out-Null
Start-Sleep -Seconds 3
function Glass-State {Get-Content "$script:Session\vehicle-glass.json" -Raw|ConvertFrom-Json}
Assert-Equal (Glass-State).enabled 1 'Native glazing handler initialized'
Assert-Equal ((Glass-State).panes.Count -gt 1) $true 'Imported windows are independently addressable'
Assert-Equal (Glass-State).broken 0 'Untouched car keeps all panes'
Save-Eyes 'vehicle-glass-intact'
$actor=Get-Native 'player.PlaceAtMe 00000007 1 100 1'
$actorRef='(StringToRef "'+('{0:X8}' -f [int]$actor)+'")'
$call='Call (CompileScript "FCGlassActors.txt") '+$carRef+' '+$actorRef+' '
Get-Native ($call+'0')|Out-Null
Start-Sleep -Seconds 3
for($i=0;$i -lt 8;$i++){Get-Native ($call+'1')|Out-Null;Start-Sleep -Milliseconds 600}
Start-Sleep -Seconds 2
Get-Native ($call+'2')|Out-Null
Glass-State|ConvertTo-Json -Depth 5|Write-Output
Assert-Equal ((Glass-State).received -gt 0) $true 'Native damage from a different actor reaches the glazing handler'
Save-Eyes 'vehicle-glass-after-native-fire'
$pane=@((Glass-State).panes | Where-Object name -eq 'FCGlassPane02')[0]
$w=$pane.world
# Place the real NPC firing line at window height, rather than asking combat
# AI to aim at the vehicle actor's pelvis (which is below its glass).
$placement=('{0:F3} {1:F3} {2:F3} 90' -f ($w[0]-350),$w[1],($w[2]-110))
Get-Native ($call+'3 '+$placement)|Out-Null
Start-Sleep -Seconds 2
for($i=0;$i -lt 5;$i++){Get-Native ($call+'1')|Out-Null;Start-Sleep -Milliseconds 600}
Start-Sleep -Seconds 1
Write-Output ('Window result: '+((Glass-State)|ConvertTo-Json -Depth 4 -Compress))
Assert-Equal ((Glass-State).broken -gt 0) $true 'A real projectile intersecting a pane shatters glass'
# This probe does not certify window penetration, melee, or multiplayer.
