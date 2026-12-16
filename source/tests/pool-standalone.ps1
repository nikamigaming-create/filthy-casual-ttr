. "$PSScriptRoot\runtime-helpers.ps1"
$script:GameLog="$script:Session\pool-native-probe.log"
function Get-Addon { return [pscustomobject]@{ nativeTopMenu=$(if((Get-Native 'MenuMode') -ne 0){1001}else{0});nativeHeadTracking=@(0,1.1,0) } }
$modules=(Get-Process -Id (Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json).pid).Modules.ModuleName
Assert-Equal ($modules -contains 'SeatedControls.dll') $false 'Standalone has no Filthy Casual TTR DLL'
Assert-Equal ($modules -contains 'SeatedInput.dll') $false 'Standalone has no seated input layer'
Assert-Equal ($modules -contains 'FilthyCasualPoolInput.dll') $true 'Standalone own input layer loaded'
Send-Game @('scof "FC-pool-compile.txt"')|Out-Null
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -25 0')
Send-Game @('load SC_QA_fixture')|Out-Null
Start-Sleep -Seconds 5
for($i=0;$i -lt 3 -and (Get-Addon).nativeTopMenu -eq 1001;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 600}
Park-Hands
Send-Game @('coc GSProspectorSaloonInterior')|Out-Null
Start-Sleep -Seconds 5
Send-Game @('player.MoveTo 00107D7B 0 -130 -24','player.SetWeaponOut 0')|Out-Null
Start-Sleep -Seconds 2
Send-Game @('CloseAllMenus')|Out-Null
Start-Sleep -Milliseconds 700
Assert-Equal (Get-Native 'MenuMode') 0 'Fixture has no dialogue or menu owning input'
Assert-Equal (Get-Native 'GetTFC') 0 'Native tracked camera before pool'
Send-Game @('Call ({ref rTableTest} => rTableTest.Activate player) (StringToRef "00107D7B")')|Out-Null
Start-Sleep -Seconds 3
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Pool starts without desktop camera'
Assert-Equal (Get-Native 'GetTFC') 0 'Pool preserves tracked camera'
$tracking=Get-Content "$script:Session\pool-tracking.json" -Raw|ConvertFrom-Json
$a=Get-Addon
$dx=$tracking.ball[0]-$a.nativeHeadTracking[0]
$dz=$tracking.ball[2]-$a.nativeHeadTracking[2]
$yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
Send-XR @("head pose 0 0.70 -0.35 $yaw -20 0")
Start-Sleep -Milliseconds 500
Save-Eyes 'pool-standalone-table'
Send-XR @('hand l grip pose -0.08 0.30 -0.60 0 0 0','hand r grip pose 0.08 0.50 -0.25 0 0 0','grip l 1','grip r 1','touch l index on','touch r index on','thumbrest l 1','thumbrest r 1')
Start-Sleep -Seconds 2
$tracking=Get-Content "$script:Session\pool-tracking.json" -Raw|ConvertFrom-Json
$ball=@($tracking.ball);$direction=@($tracking.forward)
$handYaw=[Math]::Atan2(-$direction[0],-$direction[2])*180/[Math]::PI
Send-XR @("hand l grip rot $handYaw 0 0","hand r grip rot $handYaw 0 0")
Start-Sleep -Milliseconds 500
for($adjust=0;$adjust -lt 8;$adjust++){
 $t=Get-Content "$script:Session\pool-tracking.json" -Raw|ConvertFrom-Json
 $ball=@($t.ball)
 $xr=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
 $lines=@()
 foreach($h in @('r')){
  $pose=if($h -eq 'l'){$xr.handL.pos}else{$xr.handR.pos}
  $palm=if($h -eq 'l'){$t.left}else{$t.right}
  $world=Get-Content "$script:Session\pool-state.json" -Raw|ConvertFrom-Json
  $axis=@(0,0,0);$len=0
  for($j=0;$j -lt 3;$j++){$axis[$j]=$world.ball[$j]-$world.left[$j];$len+=$axis[$j]*$axis[$j]}
  $len=[Math]::Sqrt($len)
  $error=@(0,0,0)
  for($j=0;$j -lt 3;$j++){$axis[$j]/=$len;$error[$j]=$world.ball[$j]-99*$axis[$j]-$world.right[$j]}
  $p=@(0,0,0)
  # Saloon table local +X is world +Y; measured tracking forward gives the
  # horizontal basis. Use world-space differences, not an old tracking origin.
  $p[0]=$pose[0]+.5*(-$direction[2]*$error[0]+$direction[0]*$error[1])/70
  $p[1]=$pose[1]+.5*$error[2]/70
  $p[2]=$pose[2]+.5*($direction[0]*$error[0]+$direction[2]*$error[1])/70
  $lines+=("hand {0} grip pos {1:F6} {2:F6} {3:F6}" -f $h,$p[0],$p[1],$p[2])
 }
 Send-XR $lines
 Start-Sleep -Milliseconds 600
 if($adjust -eq 7){Get-Content "$script:Session\pool-tracking.json"}
}
Save-Eyes 'pool-standalone-cue'
Get-Content "$script:Session\pool-state.json"
$xr=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
$p=@(0,0,0)
$p[0]=$xr.handR.pos[0]+.16*(-$direction[2]*$axis[0]+$direction[0]*$axis[1])
$p[1]=$xr.handR.pos[1]+.16*$axis[2]
$p[2]=$xr.handR.pos[2]+.16*($direction[0]*$axis[0]+$direction[2]*$axis[1])
$initial=@($xr.handR.pos)
Send-XR @('hand r valid off',("hand r grip pos {0:F6} {1:F6} {2:F6}" -f $p[0],$p[1],$p[2]))
Start-Sleep -Milliseconds 700
$pool=Get-Content "$script:Session\pool-state.json" -Raw|ConvertFrom-Json
Assert-Equal $pool.shots 0 'Lost tracking cannot shoot'
Send-XR @('hand r valid on')
Start-Sleep -Milliseconds 700
$pool=Get-Content "$script:Session\pool-state.json" -Raw|ConvertFrom-Json
Assert-Equal $pool.shots 0 'Reacquiring tracking cannot shoot'
Send-XR @('hand r valid off',("hand r grip pos {0:F6} {1:F6} {2:F6}" -f $initial[0],$initial[1],$initial[2]))
Start-Sleep -Milliseconds 350
Send-XR @('hand r valid on')
Start-Sleep -Milliseconds 500
if($env:POOL_VIDEO -eq '1'){
 Send-XR @('video on 30')
 $gamePid=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
 $record=Start-Process -FilePath 'C:\Users\Developer\AppData\Local\Programs\Python\Python311\python.exe' -ArgumentList @("`"$PSScriptRoot\record-eyes.py`"",'--pid',$gamePid,'--out',"`"$script:Repo\evidence\pool-player-stroke.mp4`"",'--seconds',9,'--fps',30) -WindowStyle Hidden -PassThru
 Start-Sleep -Seconds 2
}
Send-XR @(("hand r to grip {0:F6} {1:F6} {2:F6} {3:F3} 0 0 400" -f $p[0],$p[1],$p[2],$handYaw))
# Brief follow-through, then relax and watch the balls instead of keeping the
# rear forearm raised across the eye for the remainder of the recording.
Start-Sleep -Milliseconds 750
Send-XR @('grip r 0','grip l 0','hand r to grip 0.30 0.05 -0.28 0 -20 0 850','hand l to grip -0.30 0.05 -0.28 0 -20 0 850')
Start-Sleep -Milliseconds 1250
$pool=Get-Content "$script:Session\pool-state.json" -Raw|ConvertFrom-Json
Assert-Equal $pool.shots 1 'One physical forward stroke shoots exactly once'
if($env:POOL_VIDEO -eq '1'){
 if(!$record.WaitForExit(10000)){throw 'Bounded player stroke capture did not finish'}
 Assert-Equal $record.ExitCode 0 'Player pool capture completed'
 Send-XR @('video off')
}
Save-Eyes 'pool-standalone-shot'
Send-XR @('btn b press 200')
Start-Sleep -Seconds 1
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 0 'B exits pool'
Assert-Equal (Get-Native 'GetTFC') 0 'Camera remains native after pool'
