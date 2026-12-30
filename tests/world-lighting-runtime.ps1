. "$PSScriptRoot\runtime-helpers.ps1"
# XR can be focused before the native loading screen and command poll are ready.
Start-Sleep -Seconds 10
Send-XR @('capture off','spectator off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -8 0','btn a press 150')
Send-Game 'load SC_QA_scope_autosave'|Out-Null;Start-Sleep -Seconds 12
for($i=0;$i -lt 5 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 150';Start-Sleep -Milliseconds 350}
Park-Hands
Send-Game @('player.SetGhost 1','player.SetWeaponOut 0','set gamehour to 12','TogglePipBoyLight 0')|Out-Null
function Stick-Down {Send-XR 'stick r 0 -1';Start-Sleep -Milliseconds 100;Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 120}
function Press([string]$Button='a'){Send-XR "btn $Button press 100";Start-Sleep -Milliseconds 230}
function Lighting([int]$Wanted){
 $current=(Get-Addon).worldLighting.requested
 Send-Game 'sc_settings'|Out-Null;Start-Sleep -Milliseconds 250
 for($i=0;$i -lt 5;$i++){Stick-Down};Press
 Assert-Equal (Get-Addon).settingsPage 5 'World lighting is reachable through stick navigation'
 if(($Wanted -band 1) -ne ($current -band 1)){Press}
 Stick-Down
 if(($Wanted -band 2) -ne ($current -band 2)){Press}
 if($Wanted -eq 3){Save-Eyes 'world-lighting-settings'|Out-Null}
 for($back=0;$back -lt 4 -and (Get-Addon).heightMenu;$back++){Press b;Start-Sleep -Milliseconds 400}
 Start-Sleep -Milliseconds 2500
 Assert-Equal (Get-Addon).heightMenu $false 'Lighting capture closes the settings surface'
 Assert-Equal (Get-Addon).worldLighting.requested $Wanted 'Independent lighting selection applied'
}
Lighting 0
Save-Eyes 'world-lighting-exterior-off'|Out-Null
Lighting 1
Start-Sleep -Seconds 2
$a=Get-Addon;$a|Select-Object worldLighting,shadowBudget|ConvertTo-Json -Depth 4|Set-Content "$script:Repo\work\world-lighting-runtime.json"
Assert-Equal ($a.worldLighting.draws -gt 0) $true 'World shadow composite actually submitted'
Assert-Equal $a.worldLighting.sun 1 'Native sunlight shadow map rendered'
Assert-Equal $a.worldLighting.overflow 0 'Caster budget not exceeded'
Assert-Equal $a.lightingResources.volume 0 'Shadows-only allocates no volumetric target'
Save-Eyes 'world-lighting-exterior-shadows'|Out-Null
Lighting 3
Save-Eyes 'world-lighting-exterior-both'|Out-Null
Send-XR 'head to .12 1.1 .03 12 -8 0 1600';Start-Sleep -Seconds 2
Save-Eyes 'world-lighting-motion-right'|Out-Null
Send-XR 'head to -.12 1.1 -.03 -12 -8 0 2400';Start-Sleep -Seconds 3
Save-Eyes 'world-lighting-motion-left'|Out-Null
Send-XR 'head to 0 1.1 0 0 -8 0 1600';Start-Sleep -Seconds 2
Lighting 2
Save-Eyes 'world-lighting-exterior-volume'|Out-Null
Lighting 0
$before=(Get-Addon).worldLighting.draws;Start-Sleep -Seconds 1
Assert-Equal (Get-Addon).worldLighting.draws $before 'Both off stops rendering'
$a=Get-Addon
foreach($key in 'sun','lamp','volume','cacheBytes'){Assert-Equal $a.lightingResources.$key 0 "Both off releases $key"}
Send-Game 'coc SLGoodspringsCaveINT'|Out-Null;Start-Sleep -Seconds 8
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','TogglePipBoyLight 1')|Out-Null
Send-XR 'head pose 0 1.1 0 0 -8 0'
Send-XR 'hand l to grip -0.22 .95 -.46 0 50 0 700';Start-Sleep -Seconds 2
Save-Eyes 'world-lighting-tunnel-off'|Out-Null
Assert-Equal (Get-Addon).worldLighting.lamp 1 'Flashlight casts shadows with both world toggles off'
Assert-Equal (Get-Addon).worldLighting.sun 0 'Flashlight-only skips sunlight maps'
Assert-Equal (Get-Addon).worldLighting.roomMaps 0 'Flashlight-only skips room-light maps'
Lighting 3
Start-Sleep -Seconds 2
Save-Eyes 'world-lighting-tunnel-on'|Out-Null
Send-XR 'hand r to grip -.10 .98 -.68 0 0 0 700';Start-Sleep -Seconds 1
Save-Eyes 'world-lighting-hand-shadow'|Out-Null
$a=Get-Addon;$a|Select-Object worldLighting,shadowBudget|ConvertTo-Json -Depth 4|Set-Content "$script:Repo\work\world-lighting-runtime.json"
Assert-Equal $a.worldLighting.lamp 1 'Lamp-space map rendered in the tunnel'
Assert-Equal $a.worldLighting.sun 0 'Exterior sunlight stays disabled in interior cells'
Assert-Equal ($a.worldLighting.gpuSamples -gt 0) $true 'GPU query samples completed'
Send-Game 'TogglePipBoyLight 0'|Out-Null;Start-Sleep -Seconds 2
$a=Get-Addon
# Native room lights remain active while the independent world options are on.
Assert-Equal $a.lightingResources.sun 0 'No unused sun map indoors'
Assert-Equal $a.lightingResources.lamp 0 'Lamp-off releases its map'
Lighting 0
Assert-Equal (Get-Addon).worldLighting.nodes 0 'All lighting off stops scene traversal'
Write-Output 'PASS lighting rendering and independent settings; visual acceptance requires reviewing both eyes'
