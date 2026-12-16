. "$PSScriptRoot\runtime-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
. "$PSScriptRoot\showcase-navigation.ps1"
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\TTWVR 1.1.6 - Compatibility Test\NVSE\Plugins\SeatedControls.dll'
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.6 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
# Compatibility run: keep final-eye snapshots; do not overwrite showcase takes.
function Start-Take {param($Name,$Seconds)}
function Mark {param($Label) Write-Output $Label}
function Finish-Take {}
function Stop-Take {}

function Flight {Get-Content "$script:Session\flight-state.json" -Raw|ConvertFrom-Json}
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -5 0','btn a press 150')
Send-Game 'load FC_Base_Clear_Access'|Out-Null;Start-Sleep -Seconds 7
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 350}
Park-Hands;Send-Game @('set GameHour to 11','player.SetWeaponOut 0','coc PVHVertibirdInteriorCell')|Out-Null;Start-Sleep -Seconds 4
Get-Native 'Call (CompileScript "FCVertibirdTest.txt") 0'|Out-Null
Get-Native 'Call (CompileScript "FCVertibirdTest.txt") 1'|Out-Null;Start-Sleep -Seconds 2
Send-XR 'btn a press 180';Start-Sleep -Seconds 12
$deadline=[DateTime]::UtcNow.AddSeconds(35)
do{
 if((Get-Addon).menu){Send-XR 'btn a press 150'}
 Start-Sleep -Milliseconds 500;$f=Flight
}while(($f.live -ne 1 -or $f.controlling -ne 1) -and [DateTime]::UtcNow -lt $deadline)
Assert-Equal ($f.live -eq 1 -and $f.controlling -eq 1) $true 'Native pilot has live flight control'
Send-XR 'btn y press 150';Park-Hands;Start-Sleep -Seconds 1
$script:events=[Collections.Generic.List[object]]::new();Start-Take 'current-base-flyover' 180
try {
 Mark 'Pilot view and stocked native aircraft';Save-Eyes 'ttr116-flight-pilot'|Out-Null;Start-Sleep -Seconds 3
 Send-XR 'head to 0 1.1 0 -35 -15 0 1800';Start-Sleep -Seconds 3
 Send-XR 'head to 0 1.1 0 35 -15 0 2400';Start-Sleep -Seconds 3
 Send-XR 'head to 0 1.1 0 0 -5 0 1800';Start-Sleep -Seconds 2
 $before=Flight;Mark 'Left stick climbs';Send-XR 'stick l 0 .7';Start-Sleep -Seconds 5;Send-XR 'stick l 0 0'
 Assert-Equal ((Flight).z -gt $before.z+100) $true 'Left-stick climb raises the aircraft'
 Mark 'Yaw toward the base';Send-XR 'stick l .7 0';Start-Sleep -Milliseconds 5200;Send-XR 'stick l 0 0';Start-Sleep -Seconds 2
 Mark 'Forward flight with pitch';$before=Flight;Send-XR 'stick r 0 .4';Start-Sleep -Seconds 2;Send-XR 'stick r 0 0'
 $after=Flight;Assert-Equal ([Math]::Abs($after.x-$before.x)+[Math]::Abs($after.y-$before.y) -gt 80) $true 'Right stick moves the aircraft'
 Mark 'Base flyover';Face -55000 -77800 5400 2200 -65|Out-Null;Start-Sleep -Seconds 4;Save-Eyes 'ttr116-base-flyover-left'|Out-Null
 Face -51500 -78500 5500 3500 -65|Out-Null;Start-Sleep -Seconds 5;Save-Eyes 'ttr116-base-flyover-right'|Out-Null
 Send-XR 'head to 0 1.1 0 0 -15 0 2400';Start-Sleep -Seconds 3
 Mark 'Bank and translate';Send-XR 'stick r .4 0';Start-Sleep -Seconds 2;Send-XR 'stick r -.4 0';Start-Sleep -Seconds 2;Send-XR 'stick r 0 0'
 Mark 'Aircraft primary weapon';$ammo=Get-Native 'PVHAmmoCrateREF.fECP';Send-XR 'trigger r .9';Start-Sleep -Milliseconds 900;Send-XR 'trigger r 0';Start-Sleep -Seconds 2
 Write-Output "Aircraft ECP before=$ammo after=$(Get-Native 'PVHAmmoCrateREF.fECP')"
 Mark 'Return toward the landing area';Send-XR 'stick r 0 -.4';Start-Sleep -Seconds 2;Send-XR 'stick r 0 0';Start-Sleep -Seconds 2
 Send-XR 'head to 0 1.1 0 0 -28 0 2000';Start-Sleep -Seconds 3
 Mark 'Native landing';Send-XR 'btn b press 350'
 $deadline=[DateTime]::UtcNow.AddSeconds(35)
 do{Start-Sleep -Seconds 1;$piloting=Get-Native 'GetVariable "Piloting" (GetFormFromMod "Player Vertibird.esm" "000AE7")'}while($piloting -eq 1 -and [DateTime]::UtcNow -lt $deadline)
 Assert-Equal $piloting 0 'Native landing exits flight'
 Assert-Equal (Get-Native 'player.GetDead') 0 'Pilot survives the complete flight'
 Finish-Take
}finally{Stop-Take}
