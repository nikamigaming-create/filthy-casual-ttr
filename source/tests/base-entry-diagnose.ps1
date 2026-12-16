. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game @('load FC_Base_Fleet_Ready')|Out-Null
Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 140');Start-Sleep -Milliseconds 500}
Park-Hands
$m=Get-Content "$script:Repo\work\base-fleet-ready.json" -Raw|ConvertFrom-Json
function Aim-Ref([string]$hex){
 Send-Game @('sc_target '+$hex)|Out-Null
 $t=Get-Content "$script:Session\target-probe.json" -Raw|ConvertFrom-Json
 if(!$t.ok){throw "Missing bounds for $hex"}
 $a=Get-Addon;$p=$t.tracking
 $dx=$p[0];$dy=$p[1]-(.95+$a.heightOffset);$dz=$p[2]+.35
 $yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
 $pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
 Send-XR @('hand r aimtrim 0 0',"head pose 0 1.1 0 $yaw -10 0","hand r grip pose 0 .95 -.35 $yaw $pitch 0")
 Start-Sleep -Seconds 1
 Write-Output "Aim $hex tracking=$($p -join ',') yaw=$yaw pitch=$pitch"
}
Send-Game @('player.SetWeaponOut 0','player.SetPos X -55345','player.SetPos Y -77900','player.SetPos Z 5324')|Out-Null
Send-XR @('hand r aimtrim 0 0','head pose 0 1.1 0 0 -5 0','hand r grip pose 0 .95 -.35 0 0 0')
Start-Sleep -Seconds 2
Aim-Ref $m.headquartersDoor.ref
$outside=Get-Native 'player.GetParentCell'
Save-Eyes 'entry-door-before'|Out-Host
foreach($pitch in @(0)){
 Send-XR @('btn a press 180');Start-Sleep -Seconds 2
 $cell=Get-Native 'player.GetParentCell'
 Write-Output "Controller door pitch $pitch cell=$cell outside=$outside"
 if($cell -ne $outside){Save-Eyes 'entry-door-controller'|Out-Host;break}
}
Send-Game @('load FC_Base_Fleet_Ready')|Out-Null;Start-Sleep -Seconds 7
Park-Hands
$r='(StringToRef "'+$m.vehicles[0].ref+'")'
$p=@();for($i=0;$i -lt 3;$i++){$p+=Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$r+' '+$i)}
Send-Game @(('player.SetPos X '+($p[0]-120)),('player.SetPos Y '+$p[1]),('player.SetPos Z '+($p[2]+10)),'player.SetWeaponOut 0')|Out-Null
Send-XR @('head pose 0 1.1 0 180 -15 0','hand r grip pose 0 .95 -.35 180 -10 0')
Start-Sleep -Seconds 2
Aim-Ref $m.vehicles[0].ref
Write-Output ('Sneaking='+ (Get-Native 'player.IsSneaking'))
Save-Eyes 'entry-car-before'|Out-Host
Send-XR @('btn a press 180');Start-Sleep -Seconds 3
Write-Output ('Controller entry probe: '+[IO.File]::ReadAllText("$script:Session\vehicle-probe.json"))
Get-Native ('Call (CompileScript "FCReadyActivate.txt") '+$r)|Out-Null
Start-Sleep -Seconds 3
Write-Output ('Script entry probe: '+[IO.File]::ReadAllText("$script:Session\vehicle-probe.json"))
Save-Eyes 'entry-car-script'|Out-Host
Send-XR @('stick l 0 1');Start-Sleep -Seconds 3
if(Test-Path "$script:Session\vehicle-state.json"){Write-Output ('Drive state: '+[IO.File]::ReadAllText("$script:Session\vehicle-state.json"))}
Send-XR @('stick l 0 0','btn b press 180')
Write-Output 'DIAGNOSTIC COMPLETE; no save written'
