. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game 'load FC_Base_Native_Initialized'|Out-Null;Start-Sleep -Seconds 8
for($i=0;$i -lt 6 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 140';Start-Sleep -Milliseconds 500}
Park-Hands
$m=Get-Content "$script:Repo\work\base-fleet-ready.json" -Raw|ConvertFrom-Json
function Ref([string]$h){'(StringToRef "'+$h+'")'}
function Aim-Ref([string]$hex){
 Send-Game ('sc_target '+$hex)|Out-Null
 $p=(Get-Content "$script:Session\target-probe.json" -Raw|ConvertFrom-Json).tracking
 $a=Get-Addon;$dx=$p[0];$dy=$p[1]-(.95+$a.heightOffset);$dz=$p[2]+.35
 $yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI;$pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
 Send-XR @('hand r aimtrim 0 0',"head pose 0 1.1 0 $yaw -5 0","hand r grip pose 0 .95 -.35 $yaw $pitch 0")
 Start-Sleep -Milliseconds 500
}
foreach($b in @($m.buildings|Where-Object base -in @('aaaSettlementPlayerHome','aaaSettlementBarracks','aaaSettlementMarket'))){
 Get-Native ('Call (CompileScript "FCReadyDisable.txt") '+(Ref $b.ref))|Out-Null
 $b.ref='{0:X8}' -f [int](Get-Native ('Call (CompileScript "FCSettlementFind.txt") '+$b.base))
 if($b.ref -eq '00000000'){throw 'Missing native replacement'}
}
Get-Native ('Call (CompileScript "FCReadyDisable.txt") '+(Ref $m.headquartersDoor.ref))|Out-Null
$door='{0:X8}' -f [int](Get-Native 'Call (CompileScript "FCSettlementFind.txt") aaaSettlementPlayerHomeOutDoor')
$m.headquartersDoor.ref=$door;$m.headquartersDoor.z=5396;$m.headquartersDoor.x=-55455
Write-Output "New original doorway $door"
Assert-Equal (Get-Native 'GetStage aaaSettlementMainQuest') 60 'Initialization persists after fresh load'
Assert-Equal (Get-Native 'aaaSettlementPlayerMenuLogic.menuenabled') 1 'Management persists after fresh load'
Send-Game 'save FC_Base_Native_Cleaned'|Out-Null;Start-Sleep -Seconds 2
$m.save='FC_Base_Native_Cleaned';$m|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\base-native-cleaned.json"
# Bounded activation experiment: compare the fitted door with unobstructed placement.
$outside=Get-Native 'player.GetParentCell'
$entered=$false
foreach($case in @(@(-55455,-77900,5396,-55330,-77900,5324),@(-54000,-78300,5400,-53880,-78300,5324),@(-54000,-78300,5400,-54120,-78300,5324))) {
 Get-Native ('Call (CompileScript "FCReadyPlaceStatic.txt") '+(Ref $door)+" ($($case[0])) ($($case[1])) ($($case[2])) (90)")|Out-Null
 Send-Game @("player.SetPos X $($case[3])","player.SetPos Y $($case[4])","player.SetPos Z $($case[5])")|Out-Null
 Send-XR 'head pose 0 1.1 0 0 0 0';Start-Sleep -Seconds 1
 Aim-Ref $door
 $a=Get-Addon;Write-Output ('Door case '+($case -join ',')+' HUD='+($a.worldHud|ConvertTo-Json -Compress -Depth 5))
 Save-Eyes ('native-door-'+$case[3])|Out-Host
 Send-XR 'btn a press 180';Start-Sleep -Seconds 3
 $cell=Get-Native 'player.GetParentCell'
 if($cell -ne $outside){$entered=$true;Write-Output 'Controller A entered native headquarters';Save-Eyes 'native-hq-controller-interior'|Out-Host;break}
}
Write-Output "Controller door entry=$entered"
