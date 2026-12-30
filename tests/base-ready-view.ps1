. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 0 0','btn a press 150')
Send-Game @('load FC_Base_Fleet_Ready')|Out-Null
Start-Sleep -Seconds 8
Park-Hands
$m=Get-Content "$script:Repo\work\base-fleet-ready.json" -Raw|ConvertFrom-Json
$r='(StringToRef "'+$m.vehicles[0].ref+'")'
$p=@();for($i=0;$i -lt 4;$i++){$p+=Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$r+' '+$i)}
Write-Output ('Roadster XYZ/disabled: '+($p -join ','))
$bird='(GetFormFromMod "Player Vertibird.esm" "000E05")'
$b=@();for($i=0;$i -lt 4;$i++){$b+=Get-Native ('Call (CompileScript "FCSettlementValue.txt") '+$bird+' '+$i)}
Write-Output ('Aircraft XYZ/disabled: '+($b -join ','))
Send-Game @('player.SetGhost 1',('player.SetPos X '+($p[0]-400)),('player.SetPos Y '+($p[1]-400)),('player.SetPos Z '+($p[2]+10)))|Out-Null
Start-Sleep -Seconds 2
foreach($yaw in @(0,90,180,270)){
 Send-XR @("head pose 0 1.1 0 $yaw -3 0")
 Start-Sleep -Seconds 1
 Save-Eyes ('fleet-facing-'+$yaw)|Out-Host
}
