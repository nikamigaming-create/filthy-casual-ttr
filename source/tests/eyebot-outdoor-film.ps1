. "$PSScriptRoot\runtime-helpers.ps1"
. "$PSScriptRoot\casual-guide-helpers.ps1"
$crtProbe=$env:FC_CRT_PROBE -eq '1'
$script:Guide=Join-Path $script:Repo $(if($crtProbe){'work\eyebot-native-crt'}else{'work\eyebot-outdoor'})
New-Item -ItemType Directory -Path $script:Guide -Force|Out-Null
$script:CaptureNativePath='D:\TTWVR\MO2\mods\TTWVR 1.1.7 - Compatibility Test\NVSE\Plugins\TTWVR.dll'
$script:CaptureAddonPath='D:\TTWVR\MO2\mods\Filthy Casual Combined QA\NVSE\Plugins\RobCoEyebot.dll'
$reference='(GetFormFromMod "RobCo Eyebot.esp" "000802")'
Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.1 0 0 -15 0','btn a press 180')
Send-Game 'load FC_Vehicles_Stocked'|Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR 'btn a press 180';Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('tgm','tcai','player.SetWeaponOut 0','set GameHour to 11','cow WastelandNV -14 -20')|Out-Null
Start-Sleep -Seconds 4
Send-Game 'player.SetPosEx -56000 -79000 6000'|Out-Null
Start-Sleep -Seconds 3
$id='{0:X8}' -f [int32](Get-Native 'player.PlaceAtMe VCrFarmBigHorner 1')
$px=Get-Native 'player.GetPos X';$py=(Get-Native 'player.GetPos Y')+65;$pz=Get-Native 'player.GetPos Z'
Send-Game @("$id.SetPosEx $px $py $pz","$id.SetAngle Z 0","$id.SetRestrained 1")|Out-Null
foreach ($local in '000800','000803') {
    Send-Game ('Call ({ref gear} => player.AddItem gear 1 1) (GetFormFromMod "Filthy Casual Bighorner Tack.esp" "'+$local+'")')|Out-Null
}
Send-Game @("player.MoveTo $id 145 0 0",'player.SetAngle Z 270')|Out-Null
Start-Sleep -Seconds 1
function Ride-State {Get-Content "$script:Session\bighorner-state.json" -Raw|ConvertFrom-Json}
function Read-Pilot {Get-Content "$script:Session\eyebot-pilot-camera.json" -Raw|ConvertFrom-Json}
function Read-Arm {Get-Content "$script:Session\eyebot-arm-state.json" -Raw|ConvertFrom-Json}
$armPath="$script:Session\eyebot-arm-state.json"
$initialArm=if(Test-Path $armPath){(Get-Item $armPath).LastWriteTimeUtc.Ticks}else{0}
function Aim-Wrist {
    Send-XR @('head to 0 1.11 0 8 -29 0 550','hand l to grip -.07 .97 -.45 -12 47 152 550','hand r to grip .26 .82 -.31 5 36 9 550')
    Start-Sleep -Milliseconds 1200
    Send-XR 'click r press 160'
    Start-Sleep -Milliseconds 750
}
function Eyebot([string]$action){
    Send-Game ('Call ({{ref receiver}} => DispatchEvent "RobCo:Eyebot{0}" (ar_Map "device"::receiver)) {1}' -f $action,$reference)|Out-Null
}
function Open-CameraWrist {
    $previous=(Get-Item -LiteralPath $armPath).LastWriteTimeUtc.Ticks
    Aim-Wrist
    Assert-Equal ((Get-Item -LiteralPath $armPath).LastWriteTimeUtc.Ticks -gt $previous) $true 'Camera page opens on the worn Wrist-Boy'
    Send-XR @('head to 0 1.11 0 6 -32 0 850',$frontPose)
    Start-Sleep -Milliseconds 1200
}
function Select-CameraAction([int]$steps){
    for($i=0;$i -lt $steps;$i++){
        Send-XR 'click r press 110'
        Start-Sleep -Milliseconds 240
    }
}
$script:events.Clear()
Start-Take 'eyebot-outdoor' 124
try {
    Mark 'Wrist-Boy camera'
    Aim-Wrist
    if ((Get-Item $armPath).LastWriteTimeUtc.Ticks -le $initialArm) {
        Send-XR 'hand r to grip -.045 .96 -.28 0 -15 0 430'
        Start-Sleep -Milliseconds 580
        Send-XR 'trigger r .96'
        Start-Sleep -Milliseconds 140
        Send-XR 'trigger r 0'
        Start-Sleep -Milliseconds 600
        Send-XR 'hand r to grip .26 .82 -.31 5 36 9 540'
        Start-Sleep -Milliseconds 650
        Mark 'Stock TTR Wrist-Boy'
        Save-Eyes 'eyebot-outdoor-stock-wrist'|Out-Host
        Start-Sleep -Milliseconds 1600
        Aim-Wrist
    }
    $wristProof=(Get-Item $armPath).LastWriteTimeUtc.Ticks -gt $initialArm
    if ($wristProof) {
    Assert-Equal $wristProof $true 'Outdoor on-arm page opens'
    Send-XR @('head to 0 1.11 0 6 -32 0 950','hand l to grip .173 1.008 -.336 -84.2 49 166.3 950')
    Start-Sleep -Milliseconds 1300
    $frontPose='hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 1150'
    Write-Output "Wrist framing: $frontPose"
    Send-XR @($frontPose,'hand r to grip .265 .74 -.22 -16 22 0 1100')
    Start-Sleep -Milliseconds 1600
    Mark 'Front-on Wrist-Boy menu'
    Save-Eyes 'eyebot-outdoor-menu'|Out-Host
    $crtReport=Get-Content "$script:Repo\evidence\eyebot-outdoor-menu.json" -Raw|ConvertFrom-Json
    Assert-Equal $crtReport.layerCount 1 'The native CRT is visible in the world-only eye frame'
    Start-Sleep -Milliseconds 3700
    Mark 'Select the remote on the Wrist-Boy'
    Send-XR 'btn a press 160'
    Start-Sleep -Milliseconds 1400
    $before=Read-Pilot
    Assert-Equal ((Read-Arm).state -eq 1) $true 'Selecting the Remote on the wrist deploys the Eyebot'
    Mark 'Steer by the live green feed'
    Send-XR @('stick l .37 .32','stick r .47 .11')
    Start-Sleep -Milliseconds 1400
    Send-XR @('stick l center','stick r center')
    Start-Sleep -Milliseconds 1300
    $after=Read-Pilot
    Assert-Equal ($after.frames -gt $before.frames) $true 'Camera publishes more than one outdoor frame'
    $changed=0
    for($axis=0;$axis -lt 3;$axis++){$changed+=[Math]::Abs($after.direction[$axis]-$before.direction[$axis])}
    Assert-Equal ($changed -gt .12) $true 'Green preview follows the actual pilot camera angle'
    Save-Eyes 'eyebot-outdoor-pilot'|Out-Host
    if($crtProbe){
        Send-XR @('head to .045 1.085 -.045 -29 -17 0 1250',
                  'hand l to grip -.08 .91 -.42 -17 44 152 1150',
                  'hand r to grip .24 .81 -.29 -16 22 8 1150')
        Start-Sleep -Milliseconds 1500
        Assert-Equal ((Read-Arm).state -eq 1) $true 'Pilot control stays active in the wider view'
        $wideStart=Read-Pilot
        Mark 'Fly the Eyebot outdoors'
        Send-XR 'stick l -.55 .22'
        Start-Sleep -Milliseconds 1230
        Send-XR @('stick l .38 .42','stick r -.25 0','head to .025 1.085 -.035 -20 -16 0 1100')
        Start-Sleep -Milliseconds 1240
        Send-XR @('stick l center','stick r center')
        Start-Sleep -Milliseconds 890
        $wideEnd=Read-Pilot
        Assert-Equal ($wideEnd.frames -gt $wideStart.frames) $true 'The pilot view keeps updating as the player drives the Eyebot'
        Save-Eyes 'eyebot-outdoor-wide-flight'|Out-Host
        if($env:FC_CAPTURE_RECENTER -eq '1'){
            Send-XR 'btn b press 160'
            Send-XR 'head to 0 1.11 0 27 -21 0 600'
            Start-Sleep -Milliseconds 820
            Send-XR 'recenter'
            Start-Sleep -Milliseconds 900
            Mark 'Recentered capture'
            Save-Eyes 'eyebot-capture-recenter'|Out-Host
            $recenter=Get-Content "$script:Repo\evidence\eyebot-capture-recenter.json" -Raw|ConvertFrom-Json
            $projection=$recenter.layers|Where-Object type -eq 'projection'|Select-Object -First 1
            Assert-Equal ($projection.localPoseDeltaDeg -gt 20) $true 'Recentering reproduces a rotated projection reference space'
            Assert-Equal ($projection.poseDeltaDeg -lt 1.0) $true 'Projection and eye agree after resolving the reference space'
        }
        Finish-Take
        return
    }
    Send-XR 'btn a press 160';Start-Sleep -Milliseconds 430
    Mark 'Park the Eyebot on the Wrist-Boy'
    Save-Eyes 'eyebot-outdoor-parked'|Out-Host
    Start-Sleep -Milliseconds 1600
    Send-XR 'btn x press 160';Start-Sleep -Milliseconds 650
    Send-XR 'btn b press 160';Start-Sleep -Milliseconds 480
    Save-Eyes 'eyebot-outdoor-stock-return'|Out-Host
    $stock=Get-Content "$script:Repo\evidence\eyebot-outdoor-stock-return.json" -Raw|ConvertFrom-Json
    Assert-Equal ($stock.layerCount -gt 1) $true 'Closing the Eyebot restores the stock wrist display'
    Send-XR @('head to .11 1.035 -.14 -28 -22 0 930','hand l to grip -.26 .71 -.19 -8 25 4 850')
    Start-Sleep -Milliseconds 1150
    Mark 'Eyebot instrument screen'
    Save-Eyes 'eyebot-outdoor-instrument'|Out-Host
    Start-Sleep -Milliseconds 2150
    } else {
        throw 'The real Wrist-Boy did not open outdoors'
    }
    Park-Hands
    $back=(Ride-State).back
    $look=[Math]::Atan2(-$back[0],-$back[2])*180/[Math]::PI
    Send-XR ("head to 0 1.1 0 {0:F4} -10 0 950" -f $look)
    Start-Sleep -Milliseconds 960
    Mark 'Walk to the Bighorner'
    Send-XR 'stick l 0 .28'
    Start-Sleep -Milliseconds 1800
    Send-XR 'stick l center'
    Start-Sleep -Milliseconds 250
    if((Get-Native "player.GetDistance $id") -gt 110){
        Send-Game @("player.MoveTo $id 85 0 0",'player.SetAngle Z 270')|Out-Null
    }

    # Set the real deployed recorder at a measured side angle for the color take.
    Send-Game @("Call ({ref eye} => eye.SetPos X $($px+265)) $reference","Call ({ref eye} => eye.SetPos Y $($py+75)) $reference","Call ({ref eye} => eye.SetPos Z $($pz+96)) $reference","Call ({ref eye} => eye.SetAngle Z 90) $reference")|Out-Null
    Eyebot Place
    Eyebot Stay
    Eyebot Snap
    Start-Sleep -Milliseconds 450
    $snapshot=Get-Content "$script:Session\eyebot-native-snapshot.json" -Raw|ConvertFrom-Json
    Write-Output ("Outdoor snapshot: " + ($snapshot|ConvertTo-Json -Compress))
    $r=Ride-State;$p=$r.back
    $yaw=[Math]::Atan2(-$p[0],-$p[2])*180/[Math]::PI
    Send-XR ("head to 0 1.1 0 {0:F4} -8 0 700" -f $yaw)
    Start-Sleep -Milliseconds 850
    Mark 'Fit the armor and mount'
    Save-Eyes 'eyebot-outdoor-before-armor'|Out-Host
    for($attempt=0;$attempt -lt 4 -and !(Ride-State).active;$attempt++){
        $r=Ride-State;$a=Get-Addon;$s=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
        foreach($h in 0,1){
            $hand=if($h){'r'}else{'l'}
            $pos=if($h){$s.handR.pos}else{$s.handL.pos}
            $target=@($r.back)
            $distance=[Math]::Sqrt($target[0]*$target[0]+$target[2]*$target[2])
            $target[0]-=.48*$target[0]/$distance;$target[2]-=.48*$target[2]/$distance
            $q=@()
            for($j=0;$j -lt 3;$j++){$q+=($pos[$j]+$target[$j]-$a.nativeGripTracking[$h][$j])}
            $q[0]+=if($h){.09}else{-.09};$q[1]+=.12
            Send-XR ("hand {0} to grip {1:F5} {2:F5} {3:F5} {4:F4} 30 0 1050" -f $hand,$q[0],$q[1],$q[2],$yaw)
            if (!$h) {Start-Sleep -Milliseconds 275}
        }
        Start-Sleep -Milliseconds 1100
        Send-Game "$id.SetRestrained 0"|Out-Null
        Send-XR 'grip l .88'
        Start-Sleep -Milliseconds 175
        Send-XR 'grip r .86'
        Start-Sleep -Milliseconds 900
    }
    Assert-Equal (Ride-State).active $true 'Two grips mount the outdoor Bighorner'
    Assert-Equal (Ride-State).controlled $true 'Fitted saddle gives immediate control'
    $tack=Get-Content "$script:Session\tack-state.json" -Raw|ConvertFrom-Json
    Assert-Equal ($tack.ref -eq [Convert]::ToInt64($id,16) -and $tack.models[0] -and $tack.models[3]) $true 'Actual Bighorner wears saddle and plated armor'
    Send-XR @('grip l 0','grip r 0')
    Open-CameraWrist
    Select-CameraAction 3
    Mark 'Start recording from the Wrist-Boy'
    Save-Eyes 'eyebot-outdoor-record'|Out-Host
    Start-Sleep -Milliseconds 1050
    Send-XR 'btn a press 160';Start-Sleep -Milliseconds 500
    Mark 'Eyebot recording begins'
    Assert-Equal (Read-Arm).state 3 'The wrist Record action starts the native take'
    Park-Hands
    Start-Sleep -Milliseconds 520
    Send-XR @('grip l 0','grip r 0',("head to 0 1.1 0 {0:F4} -19 0 850" -f $yaw))
    Start-Sleep -Milliseconds 450
    $r=Ride-State
    $a=Get-Addon
    $xr=Get-Content "$script:Session\state.json" -Raw|ConvertFrom-Json
    $l=@()
    for($j=0;$j -lt 3;$j++){
        $l+=($xr.handL.pos[$j]+$r.sockets[0][$j]-$a.nativeGripTracking[0][$j])
    }
    $heading=$yaw*[Math]::PI/180
    $rightX=[Math]::Cos($heading); $rightZ=-[Math]::Sin($heading)
    $forwardX=-[Math]::Sin($heading); $forwardZ=-[Math]::Cos($heading)
    $restX=.24*$rightX+.12*$forwardX; $restZ=.24*$rightZ+.12*$forwardZ
    Send-XR @(
        ("hand l to grip {0:F5} {1:F5} {2:F5} {3:F4} 22 -11 900" -f $l[0],$l[1],$l[2],$yaw),
        ("hand r to grip {0:F5} .78 {1:F5} {2:F4} -18 16 1100" -f $restX,$restZ,($yaw-12))
    )
    Start-Sleep -Milliseconds 1200
    Send-XR 'grip l .78'
    Start-Sleep -Milliseconds 350
    Assert-Equal (Ride-State).held[0] 1 'Cowboy riding keeps one hand on the withers'
    Start-Sleep -Milliseconds 550
    Mark 'Wave with the free hand'
    function Move-FreeHand([float]$side,[float]$height,[float]$forward,[float]$pitch,[float]$roll,[int]$duration) {
        $x=$side*$rightX+$forward*$forwardX
        $z=$side*$rightZ+$forward*$forwardZ
        Send-XR ("hand r to grip {0:F5} {1:F5} {2:F5} {3:F3} {4:F3} {5:F3} {6}" -f $x,$height,$z,($yaw-17),$pitch,$roll,$duration)
    }
    Move-FreeHand .29 1.245 .135 76 28 830
    Send-XR ("head to {0:F4} 1.11 {1:F4} {2:F4} -5 -3 810" -f (.018*$rightX),(.018*$rightZ),($yaw-19))
    Start-Sleep -Milliseconds 875
    Move-FreeHand .331 1.26 .145 69 6 420
    Start-Sleep -Milliseconds 425
    Move-FreeHand .273 1.235 .135 77 57 450
    Start-Sleep -Milliseconds 455
    Move-FreeHand .326 1.255 .135 71 12 405
    Start-Sleep -Milliseconds 420
    Move-FreeHand .245 .815 .120 -13 15 860
    Send-XR ("head to 0 1.1 0 {0:F4} -10 0 900" -f ($yaw-4))
    Start-Sleep -Milliseconds 620
    Assert-Equal (Ride-State).held[0] 1 'Waving preserves contact with the withers'
    $pose=Get-Content "$script:Session\mounted-pose.json" -Raw|ConvertFrom-Json
    foreach($side in @('L','R')){
        $calf=$pose.bones."Bip01 $side Calf"
        $foot=$pose.bones."Bip01 $side Foot"
        Assert-Equal ([Math]::Abs($calf[0]) -gt 22 -and [Math]::Abs($foot[0]) -gt 29) $true "$side leg clears the saddle side"
    }
    Mark 'Ride out in armor'
    $position=(Ride-State).position
    $moved=$false
    foreach($steer in .29,0,-.37){
        Send-XR @('stick l 0 .48',("stick r {0:F2} 0" -f $steer),
            ("head to {0:F4} 1.105 {1:F4} {2:F4} -9 3 1100" -f (.025*$forwardX),(.025*$forwardZ),($yaw-12)),
            ("hand r to grip {0:F5} .80 {1:F5} {2:F4} -10 21 1250" -f ($restX+.025*$forwardX),($restZ+.025*$forwardZ),($yaw-8)))
        Start-Sleep -Milliseconds 1050
        Send-XR ("head to 0 1.10 0 {0:F4} -13 -1 1100" -f ($yaw+3))
        Send-XR 'stick r center'
        Start-Sleep -Milliseconds 1510
        $inMotion=Ride-State
        Send-XR @('stick l center','stick r center')
        Start-Sleep -Milliseconds 300
        $end=(Ride-State).position
        $moved=([Math]::Abs($end[0]-$position[0])+[Math]::Abs($end[1]-$position[1])) -gt 50
        if($moved){break}
        Write-Output "Mounted input speed $($inMotion.speed) at steer $steer"
    }
    Assert-Equal $moved $true 'Armored Bighorner advances under stick control'
    Save-Eyes 'eyebot-outdoor-mounted'|Out-Host
    $statusPath="$script:Session\eyebot-export-status.json"
    $applyError="$script:Session\eyebot-export-apply-error.txt"
    foreach($f in $statusPath,$applyError){if(Test-Path -LiteralPath $f){Remove-Item -LiteralPath $f}}
    Open-CameraWrist
    Mark 'Recall on the Wrist-Boy'
    Send-XR 'btn a press 160';Start-Sleep -Milliseconds 550
    Assert-Equal (Read-Arm).state 4 'The Wrist-Boy recalls the completed take'
    Select-CameraAction 4
    Mark 'Save MP4 from the Wrist-Boy'
    Save-Eyes 'eyebot-outdoor-save'|Out-Host
    Start-Sleep -Milliseconds 850
    $requested=[DateTime]::UtcNow
    Send-XR 'btn a press 160'
    $deadline=[DateTime]::UtcNow.AddSeconds(28)
    do{Start-Sleep -Milliseconds 260}while(!(Test-Path -LiteralPath $statusPath) -and [DateTime]::UtcNow -lt $deadline)
    $result=Get-Content -LiteralPath $statusPath -Raw|ConvertFrom-Json
    if($result.status -eq 0 -and $result.restoredFrames -eq $result.frames -and $result.frames -gt 30){
        $export=Get-ChildItem "$script:Session\eyebot-library" -Filter '*.mp4' -File |
            Where-Object LastWriteTimeUtc -ge $requested | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
        if(!$export){throw 'The Wrist-Boy reported a saved clip but the new MP4 is missing'}
        Copy-Item -LiteralPath $export.FullName -Destination "$script:Guide\Eyebot-Bighorner-Replay.mp4" -Force
        Write-Output "Eyebot saved $($result.frames) outdoor color frames"
    }else{
        $cause=if(Test-Path -LiteralPath $applyError){Get-Content -LiteralPath $applyError -Raw}else{''}
        throw "Outdoor Eyebot export failed at stage $($result.stage) after $($result.frames) frames. $cause"
    }
    Mark 'Dismount'
    Park-Hands
    for($press=0;$press -lt 3 -and (Ride-State).active;$press++){
        Send-XR 'btn b press 180'
        Start-Sleep -Milliseconds 800
    }
    Assert-Equal (Ride-State).active $false 'Native dismount completes'
    Mark 'Show fitted armor'
    Park-Hands
    Send-Game @("$id.SetRestrained 1","player.MoveTo $id 150 -100 0",'player.SetAngle Z 320')|Out-Null
    Start-Sleep -Milliseconds 750
    $look=(Ride-State).back
    $photoYaw=[Math]::Atan2(-$look[0],-$look[2])*180/[Math]::PI
    Send-XR ("head to 0 1.1 0 {0:F4} -10 0 700" -f $photoYaw)
    Start-Sleep -Milliseconds 1100
    Save-Eyes 'eyebot-outdoor-fitted'|Out-Host
    Finish-Take
}finally{Stop-Take}
