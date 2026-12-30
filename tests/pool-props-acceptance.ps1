# Run only through the existing isolated pool runner (recommended MaxSeconds 180).
# Native controller input only for props: no forced grab, inventory edits, or prop transforms.
. "$PSScriptRoot\pool-equipment-helpers.ps1"
$script:PropsDeadline=[DateTime]::UtcNow.AddSeconds(130)
$script:PropsPid=(Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid
$script:PropsReport=[ordered]@{schema=1;pid=$script:PropsPid;started=[DateTime]::UtcNow.ToString('o');pass=$false;steps=@();error=$null}
function Check-PropsDeadline {
 if([DateTime]::UtcNow -gt $script:PropsDeadline){throw 'Pool props acceptance exceeded its 130-second bound'}
}
function Read-Props {
 Check-PropsDeadline
 $state=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 if($state.pid -ne $script:PropsPid -or !$state.sessionRunning){throw 'Isolated session changed or stopped'}
 if(([DateTime]::UtcNow-(Get-Item "$script:Session\pool-equipment.json").LastWriteTimeUtc).TotalSeconds -gt 3){throw 'Stale equipment diagnostics'}
 return Get-PoolEquipment
}
function Read-Match {
 Check-PropsDeadline
 for($n=0;$n -lt 8;$n++){
  try{
   $file=Get-Item "$script:Session\pool-match-state.json"
   if(([DateTime]::UtcNow-$file.LastWriteTimeUtc).TotalSeconds -gt 3){throw 'Stale match snapshot'}
   return Get-Content $file.FullName -Raw|ConvertFrom-Json
  }catch{Start-Sleep -Milliseconds 60}
 }
 throw 'No fresh complete match snapshot'
}
function Read-PropMotion([uint32]$Reference) {
 $hex=($Reference -band 0xFFFFFF).ToString('X6')
 # Read the actual loaded body, never the persistent AuxVar cache.
 return Get-Native ('Call ({ref item} => item.GetCollProp (sv_Construct "%e") 8) (GetFormFromMod "Filthy Casual Pool Equipment.esp" "'+$hex+'")')
}
function Record-Props([string]$Name,$Extra=$null) {
 $entry=[ordered]@{name=$Name;time=[DateTime]::UtcNow.ToString('o');equipment=(Read-Props);extra=$Extra}
 $script:PropsReport.steps+=,$entry
}
function Catch-Prop([int]$AimItem,[int[]]$AllowedItems,[string]$Name) {
 Send-XR @('grip r 0','trigger r 0','hand r to grip .20 .65 -.45 0 40 0 600')
 Start-Sleep -Milliseconds 750
 Face-PoolItem $AimItem
 $e=Read-Props
 if(@($e.items|Where-Object {($_.held -band 2) -ne 0}).Count){throw 'Right hand must be empty before a native glove pickup'}
 $wanted=@($AllowedItems|ForEach-Object {[uint32]$e.items[$_].ref})
 Pool-Look $e.items[$AimItem].tracking 600|Out-Null
 for($n=0;$n -lt 5;$n++){
  Check-PropsDeadline
  Get-Addon|Out-Null
  $aimArgs=@("aim","--item",$AimItem,"--hand","R","--max-angle",45)
  if($AimItem -eq 4){$aimArgs+=@("--local-point",-11,0,0)}
  $raw=& python "$PSScriptRoot\pool-equipment-pose.py" @aimArgs
  if($LASTEXITCODE -ne 0){throw "Native glove aim failed for $Name"}
  $pose=$raw|ConvertFrom-Json;$p=$pose.keep_position;$angles=$pose.target_ypr
  Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 400" -f $p[0],$p[1],$p[2],$angles[0],$angles[1],$angles[2]))
  Start-Sleep -Milliseconds 520
  if($pose.axis_error_degrees -lt 2){break}
 }
 Send-XR @('grip r 1')
 Start-Sleep -Milliseconds 450
 $a=Get-Addon;$e=Read-Props
 $caught=@($AllowedItems|Where-Object {($e.items[$_].held -band 2) -ne 0})
 $pulling=@($AllowedItems|Where-Object {($e.items[$_].pull -band 2) -ne 0})
 if(!$caught.Count -and !$pulling.Count){
  $candidate=[uint32]$a.gloves[1].candidate
  Assert-Equal ($wanted -contains $candidate) $true "$Name native glove selected an allowed real reference"|Out-Host
  Record-Props "$Name-target" @{candidate=$candidate;aimItem=$AimItem}
  $s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json;$f=$a.gloves[1].forward
  Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 70" -f ($s.handR.pos[0]-.10*$f[0]),($s.handR.pos[1]-.10*$f[1]),($s.handR.pos[2]-.10*$f[2]),$angles[0],$angles[1],$angles[2]))
 }
 $trajectory=@()
 for($n=0;$n -lt 25;$n++){
  Start-Sleep -Milliseconds 150;$e=Read-Props
  $trajectory+=,@{time=[DateTime]::UtcNow.ToString("o");items=@($AllowedItems|ForEach-Object {$e.items[$_]})}
  $caught=@($AllowedItems|Where-Object {($e.items[$_].held -band 2) -ne 0})
  if($caught.Count){break}
 }
 Record-Props "$Name-flight" $trajectory
 if(!$caught.Count){Save-Eyes ("pool-props-"+$Name.Replace(" ","-")+"-miss")|Out-Host}
 Assert-Equal $caught.Count 1 "$Name reached the right hand through native pickup"|Out-Host
 $actual=[int]$caught[0]
 Assert-Equal ([uint32]$e.items[$actual].ref) $wanted[[Array]::IndexOf($AllowedItems,$actual)] "$Name held reference retains its identity"|Out-Host
 Record-Props "$Name-held" @{item=$actual;reference=$e.items[$actual].ref;motion=(Read-PropMotion $e.items[$actual].ref)}
 return $actual
}
function Drop-Prop([int]$Item,[string]$Name) {
 Send-XR @('grip r 0','trigger r 0')
 for($n=0;$n -lt 16;$n++){
  Start-Sleep -Milliseconds 150;$e=Read-Props
  if(!$e.items[$Item].held -and !$e.items[$Item].pull){break}
 }
 Assert-Equal ([int]$e.items[$Item].held -bor [int]$e.items[$Item].pull) 0 "$Name drops through native grip release"|Out-Host
 Assert-Equal $e.items[$Item].valid $true "$Name remains a loaded world reference after release"|Out-Host
 Record-Props "$Name-dropped" @{item=$Item}
}
try {
 if(!$script:PoolSessionReady){Load-ReadyPool}
 # Known clear player stance beside the table; equipment is never repositioned by the test.
 Send-Game @('player.SetPos X 440','player.SetPos Y -580','player.SetPos Z 3457')|Out-Null
 Start-Sleep -Milliseconds 700
 Ensure-PoolGameplay
 Send-XR @('hand l grip pose -.30 .65 -.10 0 40 0','hand r grip pose .25 .65 -.15 0 -30 0')
 Start-Sleep -Milliseconds 300
 $propErrors=@()
 foreach($spec in @(@{item=4;allowed=@(4);name='Rack'},@{item=5;allowed=@(5,6,7);name='Chalk'})){
  try{
   if($spec.name -eq 'Chalk'){Send-Game @('player.SetPos X 208','player.SetPos Y -305','player.SetPos Z 3457')|Out-Null;Start-Sleep -Milliseconds 700}
   $caughtItem=Catch-Prop $spec.item $spec.allowed $spec.name
   Save-Eyes ('pool-props-'+$spec.name.ToLower()+'-held')|Out-Host
   Drop-Prop $caughtItem $spec.name
  }catch{
   $propErrors+=$_.Exception.Message
   Write-Output ('PROP FAILURE: '+$_.Exception.Message)
   Record-Props ($spec.name+'-failure') $_.Exception.Message
  }
  Park-Hands
 }
 Send-Game @('PlayerRef.AuxVarSetFlt "*_FC_PoolRequest" 1')|Out-Null
 for($n=0;$n -lt 15;$n++){
  Start-Sleep -Milliseconds 180
  if((Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') -eq 1){break}
 }
 Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Practice starts through its normal request path'|Out-Host
 Send-XR @('head to 0 .50 -.35 0 -25 0 900','hand r to grip .25 .3 -.25 0 35 0 900')
 Start-Sleep -Milliseconds 1100
 Face-PoolItem 8
 $before=Read-Props;$matchBefore=Read-Match;$ballRef=[uint32]$before.items[8].ref
 Assert-Equal (Read-PropMotion $ballRef) 4 'Practice cue ball begins in verified table-owned keyframed motion'|Out-Host
 # A small lateral move on the open end of the table proves new placement, not restoration.
 $destination=@(($before.items[8].tracking[0]+.12),($before.items[8].tracking[1]+.025),$before.items[8].tracking[2])
 $ball=Catch-Prop 8 @(8) 'Cue ball'
 Assert-Equal (Read-PropMotion $ballRef) 2 'Native cue-ball pickup has verified dynamic sphere motion'|Out-Host
 Assert-Equal (Read-Match).equipmentPause 1 'Pool rules pause while the native hand owns the cue ball'|Out-Host
 for($n=0;$n -lt 12;$n++){
  $e=Read-Props;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
  Assert-Equal ($e.items[8].held -band 2) 2 'Cue ball remains natively held during placement'|Out-Host
  $delta=@(0.,0.,0.);$length=0.
  for($j=0;$j -lt 3;$j++){$delta[$j]=$destination[$j]-$e.items[8].tracking[$j];$length+=$delta[$j]*$delta[$j]}
  $length=[Math]::Sqrt($length)
  if($length -lt .012){break}
  $gain=[Math]::Min(.85,.18/[Math]::Max(.00001,$length));$p=$s.handR.pos;$r=$s.handR.ypr
  Send-XR @(("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} 400" -f ($p[0]+$delta[0]*$gain),($p[1]+$delta[1]*$gain),($p[2]+$delta[2]*$gain),$r[0],$r[1],$r[2]))
  Start-Sleep -Milliseconds 520
 }
 $e=Read-Props;$length=0.
 for($j=0;$j -lt 3;$j++){$length+=[Math]::Pow($destination[$j]-$e.items[8].tracking[$j],2)}
 $length=[Math]::Sqrt($length)
 Assert-Equal ($length -lt .02) $true 'Controller motion places the real held cue ball above the intended table spot'|Out-Host
 Drop-Prop $ball 'Cue ball'
 Park-Hands
 for($n=0;$n -lt 30;$n++){
  Start-Sleep -Milliseconds 150;$after=Read-Props;$matchAfter=Read-Match
  if($after.placements -gt $before.placements -and !$matchAfter.equipmentPause){break}
 }
 Assert-Equal ($after.placements -gt $before.placements) $true 'Settled native release produces a table-placement transition'|Out-Host
 Assert-Equal $matchAfter.equipmentPause 0 'Practice resumes after cue-ball placement'|Out-Host
 Assert-Equal (Read-PropMotion $ballRef) 4 'Placed cue ball returns to verified keyframed table ownership'|Out-Host
 $dx=$matchAfter.balls[0][0]-$matchBefore.balls[0][0];$dy=$matchAfter.balls[0][1]-$matchBefore.balls[0][1]
 Assert-Equal ([Math]::Sqrt($dx*$dx+$dy*$dy) -gt 15) $true 'Practice rules adopt the physically selected new position'|Out-Host
 Record-Props 'cue-ball-placed' @{before=$matchBefore;after=$matchAfter}
 Save-Eyes 'pool-props-ball-placed'|Out-Host
 Send-XR @('btn b press 180')
 Start-Sleep -Milliseconds 400
 Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'B cleanly ends practice after equipment handoff'|Out-Host
 Assert-Equal (Read-PropMotion $ballRef) 2 'Closing practice returns the free cue ball to native dynamic physics'|Out-Host
 if($propErrors.Count){throw ($propErrors -join "; ")}
 $script:PropsReport.pass=$true
} catch {
 $script:PropsReport.error=$_.Exception.Message
 throw
} finally {
 try{Send-XR @('grip l 0','grip r 0','trigger l 0','trigger r 0','btn b press 180')}catch{}
 $script:PropsReport.finished=[DateTime]::UtcNow.ToString('o')
 $script:PropsReport|ConvertTo-Json -Depth 20|Set-Content -LiteralPath "$script:Repo\evidence\pool-props-acceptance.json"
}
