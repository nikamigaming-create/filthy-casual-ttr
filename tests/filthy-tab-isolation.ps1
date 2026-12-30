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
    Assert-Equal $value.dataPage $backing.dataPage "$Name leaves the hidden Data page untouched"
    Assert-Equal $value.nativeActivation $backing.nativeActivation "$Name never reaches native Data activation"
    Assert-Equal $value.nativeMap $backing.nativeMap "$Name never requests the stock Map"
}
Clear-Page $general
Clear-Page $eyebot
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
Clear-Page $general
Grip
Assert-Equal (Get-Content -LiteralPath $general -Raw|ConvertFrom-Json).title 'ROBCO VOICE TERMINAL' 'Right grip advances to Voice Commands'
Check-Owner 'Voice navigation'
Park-Hands
Start-Sleep -Milliseconds 850
At-Wrist
Check-Owner 'Lowering and raising the wrist'
Clear-Page $general
Grip
Assert-Equal (Get-Content -LiteralPath $general -Raw|ConvertFrom-Json).title 'GENERAL SETTINGS' 'Right grip returns to General after the wrist is raised'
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
