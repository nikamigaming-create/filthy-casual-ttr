. "$PSScriptRoot\tack-restart-qa.ps1"
$id=('{0:X8}' -f [int32](Q 3))
Send-Game @('tgm','tcai',"$id.SetAV Health 10000",'set GameHour to 11',"$id.SetAngle Z 0")|Out-Null
function Aim-Tack {
 $r=Get-Content "$script:Session\bighorner-state.json" -Raw|ConvertFrom-Json
 $p=$r.back;$yaw=[Math]::Atan2(-$p[0],-$p[2])*180/[Math]::PI
 Send-XR ("head pose 0 1.1 0 {0:F4} -20 0" -f $yaw)
 Start-Sleep -Milliseconds 500
}
foreach($level in 0,1,2,3){
 Send-Game @("$id.AuxVarSetFlt _FC_Tack_v1 $level 1", "$id.SetAngle Z 0", "player.MoveTo $id 110 -65 0",'player.SetAngle Z 300')|Out-Null
 Start-Sleep -Milliseconds 800
 Assert-Equal (Q 8) 0 'Fit subject remains alive'
 $snap=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
 Assert-Equal @($snap.models|Where-Object {$_}).Count 1 'Exactly one selected tack model'
 Assert-Equal $snap.models[$level] $true 'Requested armor model active'
 Aim-Tack;Save-Eyes "tack-fit-$level"|Out-Host
}
Send-Game @("$id.AuxVarSetFlt _FC_Tack_v1 0 1","player.MoveTo $id 120 0 0",'player.SetAngle Z 270')|Out-Null
Start-Sleep -Milliseconds 700;Aim-Tack;Save-Eyes 'tack-fit-side'|Out-Host
Write-Output 'PASS fitted saddle and three armor variants sampled in both final eyes; visual review required.'
