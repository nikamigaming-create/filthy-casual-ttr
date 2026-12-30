$check=Get-Content "$PSScriptRoot\pool-equip-check.ps1" -Raw
$end=$check.IndexOf("Send-XR @('hand r to grip .08")
if($end -lt 0){throw 'Reviewed cue setup boundary changed'}
Invoke-Expression ($check.Substring(0,$end).Replace('$PSScriptRoot',$PSScriptRoot))
Send-Game @('player.SetPos X 81','player.SetPos Y -145','player.SetPos Z 3457','CloseAllMenus') | Out-Null
Send-XR @('input clear','hand r to grip .13 .98 -.28 0 30 0 500','hand l to grip -.30 .99 -.20 0 0 0 500')
Start-Sleep -Milliseconds 900
$shots=Count-Shots
foreach($n in 1..4){Move-Bridge;if((Read-PoolPose).stanceReady){break}}
Assert-Equal (Read-PoolPose).stanceReady $true 'Bridge hand touches the actual shaft'
Assert-Equal (Read-PoolPose).stancePhase 0 'An unclicked cue stays in native grip'
$carry=Read-PoolPose
$length=0.
for($i=0;$i -lt 3;$i++){$length+=[Math]::Pow($carry.tip[$i]-$carry.rearSocket[$i],2)}
Assert-Equal ([Math]::Abs([Math]::Sqrt($length)-1.274) -lt .06) $true 'Thin tip is ahead of the rear-hand carry socket by the measured grip length'
Assert-Equal ($carry.contactApplications -gt 0) $true 'Carried cue uses the matching physical contact frame'
Send-XR @('hand r to grip .13 .98 -.41 0 30 0 240','hand l to grip -.37 1.05 -.19 0 0 0 240')
Start-Sleep -Milliseconds 450
Assert-Equal (Count-Shots) $shots 'An ordinary cue movement is not a scored shot'
Send-XR @('trigger l .85')
Start-Sleep -Milliseconds 200
foreach($n in 1..4){Move-Bridge;if((Read-PoolPose).stancePhase -eq 1){break}}
Assert-Equal (Read-PoolPose).stancePhase 1 'Holding the left trigger before reaching the shaft engages aim'
Send-XR @('trigger r .8');Start-Sleep -Milliseconds 350
Assert-Equal (Read-PoolPose).stancePhase 2 'Deliberate lock engages guided stroke'
Send-XR @('trigger r 0','trigger l 0');Start-Sleep -Milliseconds 400
Assert-Equal (Read-PoolPose).stancePhase 0 'Releasing the left index trigger restores native handling'
$freeFrames=(Read-PoolPose).contactApplications
Send-XR @('hand r to grip .14 1.02 -.2 5 35 0 350');Start-Sleep -Milliseconds 650
Assert-Equal ((Read-PoolPose).contactApplications -gt $freeFrames) $true 'Physical carry follows the wrist after release'
Assert-Equal (Count-Shots) $shots 'Lock and release alone never score'
