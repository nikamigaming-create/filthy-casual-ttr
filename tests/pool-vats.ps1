. "$PSScriptRoot\pool-equipment-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$script:Guide=Join-Path $script:Repo 'outputs\pool-vats';New-Item -ItemType Directory -Force $script:Guide|Out-Null
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR\NVSE\Plugins\TTWVR.dll'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Pool - Equipment Development\NVSE\Plugins\FilthyCasualPool.dll'
function Planner {Get-Content "$script:Session\pool-planner.json" -Raw|ConvertFrom-Json}
function Match {Get-Content "$script:Session\pool-match-state.json" -Raw|ConvertFrom-Json}
$check=Get-Content "$PSScriptRoot\pool-equip-check.ps1" -Raw
$end=$check.IndexOf("Send-XR @('hand r to grip .08")
Invoke-Expression ($check.Substring(0,$end).Replace('$PSScriptRoot',$PSScriptRoot))
Assert-Equal (Match).mode 1 'Normal practice is separate'
Send-XR @('trigger r .8');Start-Sleep -Milliseconds 900
Assert-Equal (Planner).visible 0 'VATS disabled in normal practice'
Send-XR @('trigger r 0','btn b press 180');Start-Sleep -Milliseconds 800
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Practice exits normally'
Send-Game @('Call ({ref t} => t.Activate player) (StringToRef "00107D7B")')|Out-Null
Start-Sleep -Seconds 1
Save-Eyes 'pool-vats-mode-choice'|Out-Host
Assert-Equal (Get-Native 'MenuMode') 1 'Table presents its normal mode choice'
# Native callback is independently exercised after closing the rendered menu.
Send-Game @('CloseAllMenus','Call (CompileScript "FilthyCasualPool/ChooseMode.txt") 1')|Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Match).mode 3 'Solo Trick Shots enters through table choice callback'
Assert-Equal (Match).turn 0 'Solo mode keeps the player turn'
$e=Get-PoolEquipment;$cue=$e.items[8].world;$rack=$e.items[9].world
$dx=$rack[0]-$cue[0];$dy=$rack[1]-$cue[1];$len=[Math]::Sqrt($dx*$dx+$dy*$dy)
Send-Game @(("player.SetPos X {0:F4}" -f ($cue[0]-$dx/$len*105)),("player.SetPos Y {0:F4}" -f ($cue[1]-$dy/$len*105)), 'player.SetAngle Z 0')|Out-Null
Send-XR @('input clear','head to 0 1.2 0 0 -18 0 700','hand r to grip .24 .62 -.26 0 -25 0 700','hand l to grip -.24 .62 -.26 0 20 0 700');Start-Sleep -Milliseconds 1000
Face-PoolItem 9
$e=Get-PoolEquipment;$mid=@(0.,0.,0.);for($j=0;$j -lt 3;$j++){$mid[$j]=($e.items[8].tracking[$j]+$e.items[9].tracking[$j])*.5}
Pool-Look $mid 900
Start-Sleep -Milliseconds 800
if((Get-Native 'MenuMode') -ne 0){Send-Game @('CloseAllMenus')|Out-Null;Start-Sleep -Milliseconds 1500}
Assert-Equal (Get-Native 'MenuMode') 0 'Frontal stance is in native gameplay'
Save-Eyes 'pool-vats-front-stance'|Out-Host
Send-XR @('trigger r 0');Start-Sleep -Milliseconds 1000
Send-XR @('trigger r .70');Start-Sleep -Milliseconds 1000
Assert-Equal (Planner).visible 1 'Hold opens visible in-world prediction'
Assert-Equal ((Planner).shown -gt 0) $true 'World-space annotation nodes placed (pixels reviewed separately)'
Save-Eyes 'pool-vats-plan'|Out-Host
$shots=(Match).shots
Send-XR @('btn x press 180');Start-Sleep -Milliseconds 500
Assert-Equal (Planner).target 1 'X cycles to a real target ball'
Send-XR @('btn b press 250');Start-Sleep -Milliseconds 600
Assert-Equal (Planner).visible 0 'B closes the planner'
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Cancelling planner does not leave pool'
Assert-Equal (Match).shots $shots 'B cancellation does not shoot'
Send-XR @('trigger r 0');Start-Sleep -Milliseconds 300
Send-XR @('btn a down','trigger r .70');Start-Sleep -Milliseconds 900
Assert-Equal (Match).shots $shots 'Holding A before opening never fires'
Send-XR @('btn a up','trigger r 0');Start-Sleep -Milliseconds 400
Assert-Equal (Match).shots $shots 'Releasing trigger never fires'
$script:events.Clear();Start-Take 'solo-vats' 35
try{
 Mark 'Solo Trick Shots';Send-XR @('trigger r .70');Start-Sleep -Milliseconds 1200
 Assert-Equal (Planner).visible 1 'Planner reopens only after trigger release'
 Mark 'Point at the highlighted ball'
 for($attempt=0;$attempt -lt 4;$attempt++){
  Get-Addon|Out-Null
  $p=(& python "$PSScriptRoot\pool-equipment-pose.py" aim --item 9 --hand L --max-angle 40)|ConvertFrom-Json
  if($LASTEXITCODE -ne 0){throw 'Native target aiming failed'}
  $angles=$p.target_ypr;$pos=$p.keep_position
  Send-XR @(("hand l to grip {0:F4} {1:F4} {2:F4} {3:F3} {4:F3} {5:F3} 650" -f $pos[0],$pos[1],$pos[2],$angles[0],$angles[1],$angles[2]))
  Start-Sleep -Milliseconds 800
  if((Planner).hover -eq 1){break}
 }
 Assert-Equal (Planner).hover 1 'Native left-hand ray highlights the front ball'
 Mark 'Select ball 1';Send-XR @('trigger l .8');Start-Sleep -Milliseconds 200
 $deadline=[DateTime]::UtcNow.AddSeconds(12)
 do{Start-Sleep -Milliseconds 100;$plan=Planner}while(!$plan.routeReady -and [DateTime]::UtcNow -lt $deadline)
 Assert-Equal $plan.routeReady 1 'Selecting a real ball computes a usable route'
 Assert-Equal (Match).shots $shots 'Selecting a target never fires'
 Mark 'Aim and preview';Start-Sleep -Seconds 2
 $prediction=Planner;$prediction|ConvertTo-Json -Depth 8|Set-Content "$script:Guide\prediction.json"
 Save-Eyes 'pool-vats-confirm-plan'|Out-Host
 foreach($n in 1..4){Move-Bridge;if((Read-PoolPose).stanceReady){break}}
 Assert-Equal (Read-PoolPose).stanceReady $true 'Bridge touches the cue before assisted confirmation'
 Mark 'Confirm assisted shot';Send-XR @('btn a press 180');Start-Sleep -Milliseconds 600
 Assert-Equal (Match).shots ($shots+1) 'One explicit assisted shot reaches normal rules'
 Send-XR @('btn a press 180');Start-Sleep -Milliseconds 500
 Assert-Equal (Match).shots ($shots+1) 'Repeated A cannot shoot twice'
 Send-XR @('trigger r 0')
 $deadline=[DateTime]::UtcNow.AddSeconds(15)
 do{Start-Sleep -Milliseconds 200;$m=Match}while($m.moving -and [DateTime]::UtcNow -lt $deadline)
 Assert-Equal $m.moving 0 'Assisted shot settles under normal table physics'
 $max=0.;for($i=0;$i -lt 16;$i++){
  Assert-Equal $m.balls[$i][4] $prediction.expected[$i][2] "Predicted pocket state ball $i"
  if($m.balls[$i][4]){$dx=$m.balls[$i][0]-$prediction.expected[$i][0];$dy=$m.balls[$i][1]-$prediction.expected[$i][1];$max=[Math]::Max($max,[Math]::Sqrt($dx*$dx+$dy*$dy))}
 }
 Assert-Equal ($max -lt 1.) $true 'Predicted final positions agree with native physics within one table unit (3.2mm)'
 $m|ConvertTo-Json -Depth 8|Set-Content "$script:Guide\result.json"
 Mark 'Normal physics result';Start-Sleep -Seconds 2;Finish-Take
}finally{Stop-Take}
Send-XR @('input clear','btn b press 180');Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'Solo mode exits normally'
@{pass=$true;pid=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid;predictionError=$max;poolSHA256=(Get-FileHash $script:CaptureAddonPath).Hash}|ConvertTo-Json|Set-Content "$script:Guide\acceptance.json"
