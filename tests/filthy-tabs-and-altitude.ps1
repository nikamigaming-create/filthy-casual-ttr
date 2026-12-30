. "$PSScriptRoot\runtime-helpers.ps1"
$general=Join-Path $script:Session 'wrist-settings-state.json'
$eyebot=Join-Path $script:Session 'eyebot-arm-state.json'
function Clear-Page($File) { if(Test-Path -LiteralPath $File){Remove-Item -LiteralPath $File} }
function At-Wrist {
    Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
    Start-Sleep -Milliseconds 870
}
function Grip([string]$Side='r',[int]$Hold=195){
    Send-XR "grip $Side 1";Start-Sleep -Milliseconds $Hold
    Send-XR "grip $Side 0";Start-Sleep -Milliseconds 430
}
function Native-Wrist {
    $state=& python "$PSScriptRoot\native-wrist-state.py" $procId $moduleBase
    if($LASTEXITCODE -ne 0){throw 'Could not read the isolated TTR native wrist state'}
    $tokens=$state -split ' '
    return @{category=[int]$tokens[0];dataPage=[int]$tokens[1];nativeActivation=[uint64]$tokens[2];nativeMap=[int]$tokens[3];device=[int]$tokens[4]}
}
function Check-Owner([string]$Name){
    Assert-Equal (Get-Native 'GetActiveMenuMode') 0 "$Name keeps world view and Map closed"
    $value=Native-Wrist
    Assert-Equal $value.category 3 "$Name retains the native fourth category"
    Assert-Equal $value.dataPage $backing.dataPage "$Name leaves the hidden Data page untouched"
    Assert-Equal $value.nativeActivation $backing.nativeActivation "$Name never reaches native Data activation"
    Assert-Equal $value.nativeMap $backing.nativeMap "$Name never requests the stock Map"
}
Clear-Page $general
Clear-Page $eyebot
function Aim-AtTab([double]$u,[double]$v){
    $visible=Get-Content "$script:Repo\evidence\rc19-full-subtabs.json" -Raw | ConvertFrom-Json
    $layer=@($visible.layers | Where-Object {$_.type -eq 'quad' -and $_.sizeM[0] -gt .55 -and $_.sizeM[1] -gt .40})[0]
    if(!$layer){throw 'The full native Pip-Boy quad was not found'}
    $q=$layer.orientation
    $p=$layer.pose
    $x=($u-.5)*$layer.sizeM[0]; $y=(.5-$v)*$layer.sizeM[1]
    $targetX=$p[0]+$x*(1-2*($q[1]*$q[1]+$q[2]*$q[2]))+$y*2*($q[0]*$q[1]-$q[2]*$q[3])
    $targetY=$p[1]+$x*2*($q[0]*$q[1]+$q[2]*$q[3])+$y*(1-2*($q[0]*$q[0]+$q[2]*$q[2]))
    $targetZ=$p[2]+$x*2*($q[0]*$q[2]-$q[1]*$q[3])+$y*2*($q[1]*$q[2]+$q[0]*$q[3])
    $atX=.18;$atY=.94;$atZ=-.23
    $dx=$targetX-$atX;$dy=$targetY-$atY;$dz=$targetZ-$atZ
    $yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
    $pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
    Send-XR @('hand r aimtrim 0 0',('hand r grip pose {0} {1} {2} {3} {4} 0' -f $atX,$atY,$atZ,$yaw,$pitch))
    Start-Sleep -Milliseconds 700
}

Send-XR @('spectator off','capture off','input clear','profile touch','head valid on','head pose 0 1.11 0 8 -29 0')
Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null
Start-Sleep -Seconds 7
for($i=0;$i -lt 9 -and (Get-Native 'GetActiveMenuMode') -eq 1001;++$i){Send-Game 'MenuTapKey 28'|Out-Null;Start-Sleep -Milliseconds 450}
Send-Game @('player.SetWeaponOut 0','coc GSProspectorSaloonInterior')|Out-Null
Start-Sleep -Seconds 6
Send-Game @('player.SetPosEx 225 -275 3457','player.SetAngle Z 0')|Out-Null
$procId=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$module=(Get-Process -Id $procId).Modules | Where-Object ModuleName -ieq 'TTWVR.dll' | Select-Object -First 1
if(!$module){throw 'TTR did not load into the fixture'}
$moduleBase=$module.BaseAddress.ToInt64().ToString('X')
At-Wrist
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 450
for($i=0;$i -lt 4 -and (Native-Wrist).category -ne 2;++$i){Grip}
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 450
Assert-Equal (Native-Wrist).category 2 'Stock Data is reachable'
for($i=0;$i -lt 5 -and (Native-Wrist).dataPage -ne 2;++$i){Grip}
$backing=Native-Wrist
Assert-Equal $backing.dataPage 2 'The stock quest list is the prepared backing page'
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 450
Grip
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 570
Assert-Equal (Get-Content -LiteralPath $general -Raw|ConvertFrom-Json).title 'GENERAL SETTINGS' 'The fourth category opens FILTHY'
Check-Owner 'Category entry'
Send-XR 'stick r 0 -.9';Start-Sleep -Milliseconds 900;Send-XR 'stick r center'
Check-Owner 'Repeated stick navigation'
Send-XR 'btn a press 1400';Start-Sleep -Milliseconds 1600
Check-Owner 'Long activation in a settings menu'
Send-XR 'btn b press 170';Start-Sleep -Milliseconds 450
Grip
Assert-Equal (Test-Path -LiteralPath $eyebot) $true 'Right grip opens the installed Eyebot page'
Check-Owner 'Eyebot navigation'
$snapshot=Join-Path $script:Session 'eyebot-native-snapshot.json'
Clear-Page $snapshot
Send-XR 'btn a press 160';Start-Sleep -Milliseconds 1050
Assert-Equal (Get-Content -LiteralPath $eyebot -Raw|ConvertFrom-Json).state 1 'Eyebot deploys using the existing game scripts'
function Bot-Z { Get-Native 'Call ({ref robotRef} => robotRef.GetPos Z) (GetFormFromMod "RobCo Eyebot.esp" "000802")' }
$start=Bot-Z
Send-XR 'trigger r .82'
Start-Sleep -Milliseconds 520
Send-XR 'trigger r 0'
$up=Bot-Z
Write-Output "Eyebot height start=$start raised=$up"
Assert-Equal ($up -gt $start+3) $true 'Right trigger raises the actual Eyebot'
Send-XR 'trigger l .82'
Start-Sleep -Milliseconds 430
Send-XR 'trigger l 0'
$down=Bot-Z
Write-Output "Eyebot lowered=$down"
Assert-Equal ($down -lt $up-3) $true 'Left trigger lowers the actual Eyebot'
Start-Sleep -Milliseconds 350
Assert-Equal ([Math]::Abs((Bot-Z)-$down) -lt 1) $true 'Released triggers hold altitude'
Check-Owner 'Piloting with either trigger'
Send-XR 'btn a press 160';Start-Sleep -Milliseconds 750
Assert-Equal (Get-Content -LiteralPath $eyebot -Raw|ConvertFrom-Json).state 2 'Eyebot parks'
Send-XR 'btn x press 160'
for($i=0;$i -lt 14 -and !(Test-Path -LiteralPath $snapshot);++$i){Start-Sleep -Milliseconds 240}
Assert-Equal (Get-Content -LiteralPath $snapshot -Raw|ConvertFrom-Json).savedProof $true 'The extracted native camera code captures a real Eyebot snapshot'
Check-Owner 'Eyebot camera actions'
Clear-Page $general
Grip
Assert-Equal (Get-Content -LiteralPath $general -Raw|ConvertFrom-Json).title 'ROBCO VOICE TERMINAL' 'Right grip advances to Voice Commands'
Check-Owner 'Voice navigation'
Send-XR @('head to 0 1.11 0 6 -32 0 700','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
Start-Sleep -Milliseconds 1100
Save-Eyes 'rc19-wrist-voice-subtabs' | Out-Host
At-Wrist
Park-Hands
Start-Sleep -Milliseconds 850
At-Wrist
Check-Owner 'Lowering and raising the wrist'
for($i=0;$i -lt 6;++$i){
    Grip
    Check-Owner 'Wrist subtab cycle'
    if((Get-Content -LiteralPath $general -Raw|ConvertFrom-Json).title -eq 'GENERAL SETTINGS'){break}
}
Assert-Equal (Get-Content -LiteralPath $general -Raw|ConvertFrom-Json).title 'GENERAL SETTINGS' 'Subtab cycle returns to General after the wrist is raised'
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 450
Grip
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 450
Assert-Equal (Native-Wrist).category 1 'The normal category gesture goes from FILTHY to native Stats'
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 450
Grip
Grip
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 450
Assert-Equal (Native-Wrist).category 2 'The native category cycle returns to Data'
$prior=(Native-Wrist).dataPage
Grip
Assert-Equal ((Native-Wrist).dataPage -ne $prior) $true 'Native Data pages can still change outside FILTHY'

$device=Join-Path $script:Session 'wrist-settings-state.json'
$suiteStart=[DateTime]::UtcNow
function Grip-Once([string]$Hand){
    Send-XR "grip $Hand .99";Start-Sleep -Milliseconds 200
    Send-XR "grip $Hand 0";Start-Sleep -Milliseconds 450
}
function Menu-Selected {
    if((Test-Path -LiteralPath $device) -and (Get-Item -LiteralPath $device).LastWriteTimeUtc -gt $suiteStart){
        Get-Content -LiteralPath $device -Raw | ConvertFrom-Json
    }
}

Send-XR @('spectator off','capture off','input clear','profile touch','head valid on','head pose 0 1.11 0 8 -29 0')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 9 -and (Get-Native 'GetActiveMenuMode') -eq 1001;++$i){Send-Game 'MenuTapKey 28'|Out-Null;Start-Sleep -Milliseconds 470}
Send-Game @('player.SetWeaponOut 0','coc GSProspectorSaloonInterior') | Out-Null
Start-Sleep -Seconds 7
Send-Game @('player.SetPos X 225','player.SetPos Y -275','player.SetPos Z 3457','player.SetAngle Z 0') | Out-Null
Send-XR @('head pose 0 1.11 0 8 -29 0','hand l to grip -.07 .97 -.45 -12 47 152 950','hand r to grip -.045 .96 -.28 0 -15 0 750')
Start-Sleep -Milliseconds 1150
Send-XR 'trigger l .96';Start-Sleep -Milliseconds 190;Send-XR 'trigger l 0';Start-Sleep -Milliseconds 850
Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'Native left trigger opens the full Pip-Boy to Items'
if(Test-Path -LiteralPath $device){Remove-Item -LiteralPath $device}
Send-XR 'hand r to grip .22 .80 -.28 0 -50 0 720'
Start-Sleep -Milliseconds 850
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 450
for($i=0;$i -lt 4;++$i){
    Grip-Once r
    if((Get-Native 'GetActiveMenuMode') -eq 1005){break}
}
Send-XR 'trigger r 0'
Start-Sleep -Milliseconds 450
Assert-Equal (Menu-Selected).onArm 0 'Native grip routes the full Pip-Boy to FILTHY'
Assert-Equal (Menu-Selected).title 'GENERAL SETTINGS' 'General is available on the full Pip-Boy'
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Full FILTHY owns the native menu'
foreach($id in 1002,1003,1023){
    Assert-Equal (Get-Native "MenuMode $id") 0 "Stock category $id is inactive inside FILTHY"
}
Save-Eyes 'rc19-full-subtabs' | Out-Host
function Click-Page([double]$u) {
    Aim-AtTab $u .836
    Send-XR 'trigger r .96';Start-Sleep -Milliseconds 240;Send-XR 'trigger r 0'
    Start-Sleep -Milliseconds 700
}
Click-Page (400/960)
Assert-Equal (Menu-Selected).title 'ROBCO VOICE TERMINAL' 'Point and click opens Voice Commands'
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Pointing to Voice preserves native FILTHY'
Save-Eyes 'rc19-full-voice-subtabs' | Out-Host
Click-Page (240/960)
Assert-Equal ((Get-Item $eyebot).LastWriteTimeUtc -gt $suiteStart) $true 'Point and click selects Eyebot'
Click-Page (80/960)
Assert-Equal (Menu-Selected).title 'GENERAL SETTINGS' 'Point and click returns to General'
$eyeFile=Join-Path $script:Session 'eyebot-arm-state.json'
if(Test-Path -LiteralPath $eyeFile){Remove-Item -LiteralPath $eyeFile}
Send-XR 'btn x press 160';Start-Sleep -Milliseconds 640
Assert-Equal ((Get-Item $eyeFile).LastWriteTimeUtc -gt $suiteStart) $true 'X opens Eyebot in the full Pip-Boy'
Save-Eyes 'rc18-current-full-eyebot' | Out-Host
Send-XR 'btn x press 160';Start-Sleep -Milliseconds 640
Assert-Equal (Menu-Selected).title 'ROBCO VOICE TERMINAL' 'X opens Voice Commands in the full Pip-Boy'
Save-Eyes 'rc18-current-full-voice' | Out-Host
for($i=0;$i -lt 6;++$i){
    Send-XR 'btn x press 160';Start-Sleep -Milliseconds 640
    Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Page cycling retains native FILTHY'
    if((Menu-Selected).title -eq 'GENERAL SETTINGS'){break}
}
Assert-Equal (Menu-Selected).title 'GENERAL SETTINGS' 'X wraps to General in the full Pip-Boy'
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 450
Grip-Once r
Assert-Equal (Get-Native 'GetActiveMenuMode') 1003 'Right grip leaves FILTHY for native Stats'
Grip-Once l
Assert-Equal (Get-Native 'GetActiveMenuMode') 1005 'Left grip returns from Stats to FILTHY'
Grip-Once l
Assert-Equal (Get-Native 'GetActiveMenuMode') 1023 'Left grip returns from FILTHY to native Data'
Send-XR @('trigger r 0','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 840
Send-XR 'trigger l .96';Start-Sleep -Milliseconds 190;Send-XR 'trigger l 0'
Start-Sleep -Milliseconds 720
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'The same native left trigger closes the full Pip-Boy'
Park-Hands
Start-Sleep -Milliseconds 700
Send-XR 'click l press 170'
Start-Sleep -Milliseconds 750
$wait=Get-Native 'GetActiveMenuMode'
Assert-Equal $wait 1012 'Left stick click reaches the native Wait menu'
