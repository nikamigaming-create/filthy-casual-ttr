# All three images of each subject use the same eye, lamp, hand and camera.
# Disable only the selected casters in the middle image.
. "$PSScriptRoot/flashlight-aim.ps1"
$filter=Join-Path $Session 'wrist-shadow-filter.txt'
if(Test-Path -LiteralPath $filter){throw 'The shadow filter slot is occupied'}
$mode=if($RasterOnly){'Raster'}else{'RT'}
$fallback=$WithoutUpscalerHost -and $RayTracingAtStartup -and
    (Select-String -LiteralPath $addonLog -Pattern 'mesh suppressed=\d RT requested=1 composite recent=0' -Quiet) -and
    !(Select-String -LiteralPath $addonLog -Pattern 'RT wrist shadow draw eye=\d mapped=1' -Quiet)
if($fallback){
    $mode='Raster'
    Write-Host 'Testing the raster fallback with the RT setting enabled and the native composite unavailable.'
}
if($mode -eq 'RT' -and (Select-String -LiteralPath $log -SimpleMatch 'Ray Tracing is off for this session' -Quiet)){
    throw 'The native RT renderer rejected the composite'
}
function Read-Lamp {
    Start-Sleep -Milliseconds 1100
    $line=Get-Content -LiteralPath $addonLog -Tail 16 | Where-Object {$_ -match "$mode wrist emitter"} | Select-Object -Last 1
    if($line -notmatch 'origin=([^ ]+) direction=([^ ]+)'){throw 'Missing live lamp pose'}
    return @{origin=[double[]]($Matches[1].Split(','));direction=[double[]]($Matches[2].Split(','))}
}
function Shadow-Triple([string]$subject,[int]$skip){
    $sample=0
    $paths=foreach($omit in 0,$skip,0){
        if($subject -eq 'Finger motion'){
            if($sample -eq 1){Send-XR 'hand r grip pose .27 .60 -.54 70 0 75'}
            else{Send-XR 'hand r grip pose .07 .60 -.54 70 0 75'}
        }
        [IO.File]::WriteAllText($filter,[string]$omit)
        Start-Sleep -Milliseconds 1750
        $lines=Get-Content -LiteralPath $addonLog -Tail 16
        $state=$lines | Where-Object {$_ -match 'Wrist shadow offhand='} | Select-Object -Last 1
        if($state -notmatch "filter=$omit$"){throw "Renderer did not apply $subject filter $omit"}
        $stats=$lines | Where-Object {$_ -match 'Wrist shadow maps='} | Select-Object -Last 1
        Write-Host "$subject $state $stats"
        if($sample -eq 0){
            $start=(Get-SimulatorState).frame
            $timer=[Diagnostics.Stopwatch]::StartNew()
            Start-Sleep -Seconds 3
            $end=(Get-SimulatorState).frame
            Write-Host ("{0} {1} submitted stereo frames/s {2:F1}" -f $mode,$subject,(($end-$start)/$timer.Elapsed.TotalSeconds))
        }
        $shot=& "$Repo/xrsim/xrsim-shot.ps1" -Dir $Session -Tag $tags[3+$sample] -Quiet
        if($shot.ProjViews -ne 2 -or $shot.NonBlackPctL -lt 1 -or $shot.NonBlackPctR -lt 1){throw 'Lost stereo scene'}
        $shot.Left
        $shot.Right
        $sample++
    }
    if($subject -eq 'Foliage'){
        Send-Ttr 'console TogglePipBoyLight 0'
        Start-Sleep -Seconds 2
        $dark=& "$Repo/xrsim/xrsim-shot.ps1" -Dir $Session -Tag $tags[6] -Quiet
        $paths+=@($dark.Left,$dark.Right)
        Send-Ttr 'console TogglePipBoyLight 1'
    }
    & python "$PSScriptRoot/ttr120-shadow-subjects.py" $mode $subject $review @paths
    if($LASTEXITCODE){$subjectFailures.Add($subject)}
}
function Align-Offhand {
    $position='-.075 .93 .02'
    Send-XR @("hand l grip pose $position -25 42 -12",'hand r grip pose .07 .60 -.54 70 0 75')
    Start-Sleep -Seconds 2
    $yaw=-25.0
    $pitch=42.0
    for($pass=0;$pass -lt 3;$pass++){
        $line=Get-Content -LiteralPath $addonLog -Tail 16 | Where-Object {$_ -match 'Wrist shadow offhand='} | Select-Object -Last 1
        if($line -notmatch 'index=([^ ]+)'){throw 'Missing tracked right index joint'}
        $target=[double[]]$Matches[1].Split(',')
        $aim=Aim-Lamp $target {Read-Lamp} $position $yaw $pitch -12
        $yaw=$aim.yaw
        $pitch=$aim.pitch
        Write-Host ("Beam to right index error {0:F2} degrees, yaw {1:F1}, pitch {2:F1}" -f $aim.error,$yaw,$pitch)
        if($aim.error -lt 3){
            $line=Get-Content -LiteralPath $addonLog -Tail 16 | Where-Object {$_ -match 'Wrist shadow offhand='} | Select-Object -Last 1
            if($line -match 'index=([^ ]+)'){
                $current=[double[]]$Matches[1].Split(',')
                $drift=0
                foreach($i in 0..2){$drift+=[math]::Pow($current[$i]-$target[$i],2)}
                if($drift -lt 1){return}
            }
        }
    }
    Write-Warning 'Right wrist alignment did not converge'
}
$review=if($ReviewImages){$contactSheet}else{'-'}
$subjectFailures=[Collections.Generic.List[string]]::new()
try {
    if(!$AirOnly){
        Send-XR @('head pose 0 1.11 0 -18 -48 0','hand r grip pose .45 .52 .05 0 0 0','hand l grip pose -.15 .96 -.44 -25 0 -12')
        $paths=foreach($sample in 0..3){
            $omit=if($sample -eq 1){3}else{0}
            [IO.File]::WriteAllText($filter,[string]$omit)
            if($sample -eq 3){Send-Ttr 'console TogglePipBoyLight 0'}
            Start-Sleep -Milliseconds 1800
            $shot=& "$Repo/xrsim/xrsim-shot.ps1" -Dir $Session -Tag $tags[3+$sample] -Quiet
            if($shot.ProjViews -ne 2){throw 'Ground fixture lost stereo'}
            $shot.Left
            $shot.Right
        }
        $groundSheet=if($ReviewImages){Join-Path $Repo "work/ttr120-ground-$mode.jpg"}else{'-'}
        & python "$PSScriptRoot/ttr120-ground.py" $groundSheet @paths
        if($LASTEXITCODE){throw 'Ground fixture did not illuminate a receiver in both eyes'}
        Send-Ttr 'console TogglePipBoyLight 1'
        if($GroundOnly){
            if($mode -eq 'RT'){
                foreach($eye in 0,1){
                    if(!(Select-String -LiteralPath $addonLog -Pattern "RT wrist shadow draw eye=$eye mapped=1" -Quiet)){
                        throw "Ground check never reached the traced composite in eye $eye"
                    }
                }
            }
            return
        }
    }
    if(!$AirOnly){
        Send-XR 'head pose 0 1.11 0 -20 -32 0'
        Start-Sleep -Seconds 2
        Align-Offhand
        Shadow-Triple 'Hand' 1
        Shadow-Triple 'Finger motion' 0
    }
    Send-XR 'hand r grip pose .45 .52 .05 0 0 0'
    if(!$AirOnly){
        Send-XR @('head pose 0 1.11 0 6 -48 0',$lampPose)
        Shadow-Triple 'Wall' 3
    }
    Send-Ttr 'console cow WastelandNV 5 -22'
    Start-Sleep -Seconds 5
    Send-Ttr 'console player.SetPosEx 22370 -88244 7518'
    Send-Ttr 'console player.SetAngle Z 0'
    Send-Ttr 'console set GameHour to 23'
    Send-XR 'head pose 0 .95 0 23 -30 0'
    Send-Ttr 'console TogglePipBoyLight 1'
    Start-Sleep -Seconds 2
    if(!$AirOnly){
        $aim=Aim-Lamp @(22407.8,-88122.2,7546) {Read-Lamp}
        Write-Host "Foliage aim error $($aim.error) degrees"
        if($aim.error -gt 3){throw 'Wrist missed the foliage fixture'}
        Shadow-Triple 'Foliage' 2
    }
    # Aim above the terrain. In this view a lamp response in the sky comes
    # from the shaft between the eye and sky, independently of a wall spot.
    Send-XR 'head pose 0 .95 0 0 20 0'
    $skyAim=Aim-Lamp @(22450,-88120,7740) {Read-Lamp}
    if($skyAim.error -gt 3){throw 'Wrist missed the sky fixture'}
    $sample=0
    $skyPaths=foreach($power in 0,1,0){
        Send-Ttr "console TogglePipBoyLight $power"
        Start-Sleep -Milliseconds 1500
        $shot=& "$Repo/xrsim/xrsim-shot.ps1" -Dir $Session -Tag $tags[3+$sample] -Quiet
        if($shot.ProjViews -ne 2){throw 'Sky fixture lost stereo'}
        $shot.Left
        $shot.Right
        $sample++
    }
    & python "$PSScriptRoot/ttr120-shadow-subjects.py" $mode 'Beam in air' $review @skyPaths
    if($LASTEXITCODE){$subjectFailures.Add('Beam in air')}
    if($mode -eq 'RT'){
        foreach($eye in 0,1){
            if(!(Select-String -LiteralPath $addonLog -Pattern "RT wrist shadow draw eye=$eye mapped=1" -Quiet)){
                throw "The final native composite did not bind the wrist map for eye $eye"
            }
        }
    }
    if($subjectFailures.Count){throw "Insufficient caster response for $($subjectFailures -join ', ')"}
} finally {
    [IO.File]::Delete($filter)
}
