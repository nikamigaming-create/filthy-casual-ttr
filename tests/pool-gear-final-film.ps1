. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
Send-Game @('player.MoveTo 00104E85 0 100 0','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('expr SunnyRef.Activate player')|Out-Null
Start-Sleep -Seconds 6
$a=Get-Addon;Pool-Look $a.speakerTracking 600
Send-XR @('btn a press 200')
$limit=[DateTime]::UtcNow.AddSeconds(15)
do{Start-Sleep -Milliseconds 150;$active=Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"'}while(!$active -and [DateTime]::UtcNow -lt $limit)
Assert-Equal $active 1 'Native dialogue finishes before the equipment fixture'
Send-XR @('btn b press 200')
Start-Sleep -Seconds 2
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Cancel before Sunny starts a stroke'
Assert-Equal (Get-Native 'MenuMode') 0 'Fixture is normal gameplay'
Send-Game @('player.MoveTo 00107D7B 150 -50 -24')|Out-Null
Start-Sleep -Seconds 2

. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'outputs\pool-equipment'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Pool - Equipment Development\NVSE\Plugins\FilthyCasualPool.dll'
$defs=Get-Content "$PSScriptRoot\pool-props-acceptance.ps1" -Raw
$defs=($defs -split '(?m)^try \{',2)[0];$defs=$defs.Replace('$PSScriptRoot',$PSScriptRoot)
$defs=$defs.Replace('Record-Props "$Name-target" @{candidate=$candidate;aimItem=$AimItem}','Record-Props "$Name-target" @{candidate=$candidate;aimItem=$AimItem};if($Name -eq "Rack"){$trace=Start-Process python.exe -ArgumentList @("D:\code\ttwvr-seated-controls\tests\rack-native-trace.py","--seconds","10","--hz","20") -WindowStyle Hidden -PassThru;Start-Sleep -Milliseconds 350}')
Invoke-Expression $defs
$script:PropsDeadline=[DateTime]::UtcNow.AddSeconds(180)
foreach($spec in @(@{item=4;allowed=@(4);name='Rack';x=382;y=-420},@{item=5;allowed=@(5,6,7);name='Chalk';x=208;y=-305})){
 try{
  Ensure-PoolGameplay
  Send-Game @(("player.SetPos X {0}" -f $spec.x),("player.SetPos Y {0}" -f $spec.y),'player.SetPos Z 3457')|Out-Null
  Park-Hands;Send-XR @('head to 0 1.1 0 0 -20 0 700');Start-Sleep -Milliseconds 900
  $script:events.Clear();Start-Take ($spec.name.ToLower()+'-equipment-shortflick') 40;Mark ('Pick up the '+$spec.name.ToLower())
  $caught=Catch-Prop $spec.item $spec.allowed $spec.name
  Mark ('Hold the '+$spec.name.ToLower());Start-Sleep -Seconds 3
  Drop-Prop $caught $spec.name;Mark 'Release back into the room';Start-Sleep -Seconds 3;Finish-Take
 }catch{Write-Output $_}finally{Stop-Take;Send-XR @('grip r 0','grip l 0')}
}
$script:PropsReport|ConvertTo-Json -Depth 20|Set-Content "$script:Repo\work\pool-equipment\gear-film-report.json"
Write-Output 'GEAR COMPLETE INSPECTION WINDOW'
for($i=0;$i -lt 20;$i++){if(Test-Path "$script:Repo\work\pool-equipment\finish-live.txt"){break};Start-Sleep -Seconds 30}
