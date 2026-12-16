. "$PSScriptRoot\tack-restart-qa.ps1"
$id=('{0:X8}' -f [int32](Q 3))
Send-Game @('tgm','tcai',"$id.SetAV Health 10000",'set GameHour to 11',"$id.SetAngle Z 0")|Out-Null
function Gear([int]$saddle,[int]$level,[int]$bags) {
 Assert-Equal (Get-Native ('Call (CompileScript "FCTackSet.txt") '+$animal+" $saddle $level $bags")) 1 'Native independent inventory selection'
 Start-Sleep -Milliseconds 1000
 $snap=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
 $expected=@(($saddle -ne 0),($level -eq 1),($level -eq 2),($level -eq 3),($bags -ne 0))
 Assert-Equal ($snap.models -join ',') ($expected -join ',') 'Every requested bone component attaches independently'
 for($i=0;$i -lt 5;$i++){Assert-Equal $snap.components[$i] $(if($expected[$i]){$snap.expected[$i]}else{0}) 'No partial or leftover armor components'}
 Assert-Equal (Q 7) (@(0,3,6,10)[$level]) 'Exactly the selected armor DT'
}
function Aim-Tack {
 Send-Game "$id.SetRestrained 1"|Out-Null
 Start-Sleep -Milliseconds 400
 Send-Game @("player.MoveTo $id 115 60 0",'player.SetAngle Z 240')|Out-Null
 Start-Sleep -Milliseconds 700
 $r=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
 Assert-Equal $r.ref ([Convert]::ToInt64($id,16)) 'Camera tracks the exact equipped animal'
 $p=$r.center;$yaw=[Math]::Atan2(-$p[0],.55-$p[2])*180/[Math]::PI
 Send-XR ("head pose 0 1.1 0.55 {0:F4} -10 0" -f $yaw)
 Start-Sleep -Milliseconds 400
}
Send-Game @("player.MoveTo $id 100 85 0",'player.SetAngle Z 220')|Out-Null
foreach($level in 1,2,3){
 Gear 0 $level 0;Aim-Tack;Save-Eyes "armor-$level-front"|Out-Host
 Assert-Equal (Q 8) 0 'Armor subject remains alive'
 Send-Game "$id.PlayGroup Forward 1"|Out-Null;Start-Sleep -Milliseconds 1200;Aim-Tack
 Save-Eyes "armor-$level-moving"|Out-Host
 Send-Game "$id.PlayGroup Idle 1"|Out-Null
}
Gear 1 0 0;Gear 0 0 1;Gear 1 3 1
Send-Game @("player.MoveTo $id 130 0 0",'player.SetAngle Z 270')|Out-Null;Aim-Tack;Save-Eyes 'armor-combined-side'|Out-Host
# Actual remappable A/X near the pannier opens the living animal's inventory, not a bespoke overlay.
$snap=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
$a=Get-Addon;$xr=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
$target=@($snap.bagPoints | Sort-Object { [Math]::Abs($_[0]) } | Select-Object -First 1)
# Use the bag on the player's near side, via the real right-hand A input.
$target=$snap.bagPoints[1];$q=@();for($i=0;$i -lt 3;$i++){$q+=($xr.handR.pos[$i]+$target[$i]-$a.nativeGripTracking[1][$i])}
Send-XR ("hand r to grip {0:F5} {1:F5} {2:F5} 0 0 0 700" -f $q[0],$q[1],$q[2]);Start-Sleep -Milliseconds 900
Send-XR 'btn a press 250';Start-Sleep -Milliseconds 700
Assert-Equal (Get-Addon).menu 1 'Activating owned panniers opens native cargo inventory'
Save-Eyes 'armor-bags-inventory'|Out-Host
Send-XR 'btn b press 200';Start-Sleep -Milliseconds 500
for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR 'btn y press 200';Start-Sleep -Milliseconds 400}
Send-Game @("$id.AddItem Caps001 37 1",'save FC_QA_Tack_Modular')|Out-Null;Start-Sleep -Seconds 1
Send-Game 'load FC_QA_Tack_Modular'|Out-Null;Start-Sleep -Seconds 6
for($i=0;$i -lt 4 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 180';Start-Sleep -Milliseconds 400}
Assert-Equal (Get-Native ('Call (CompileScript "FCTackCargo.txt") '+$animal)) 37 'Cargo survives save/reload'
$snap=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
Assert-Equal ($snap.models -join ',') 'True,False,False,True,True' 'All independent equipped pieces survive reload'
Assert-Equal (Q 7) 10 'No repeated armor bonus after reload'
Gear 0 0 0
Assert-Equal (Q 7) 0 'Removing armor restores prior DT'
Write-Output 'PASS modular equipment, native bag inventory, save/reload, cargo and removal. Visual motion review still required.'
