. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment

function Workshop {
    for ($i = 0; $i -lt 15; ++$i) {
        try { return Get-Content -LiteralPath "$script:Session\physical-workshop.json" -Raw | ConvertFrom-Json } catch { Start-Sleep -Milliseconds 50 }
    }
    throw 'Physical Workshop did not report'
}

function Start-Proof([string]$Name, [int]$Seconds) {
    if($privateQA){return}
    $script:video=Join-Path $script:Repo "work\physical-workshop\$Name.mp4"
    $script:stop=Join-Path $script:Repo "work\physical-workshop\$Name.stop"
    Remove-Item -LiteralPath $script:stop,([IO.Path]::ChangeExtension($script:video,'.ready.json')) -ErrorAction SilentlyContinue
    Send-XR 'video on'
    $s=Get-Content -LiteralPath "$script:Session\state.json" -Raw | ConvertFrom-Json
    $recordArgs=@("`"$script:Repo\tests\record-eyes.py`"",'--pid',$s.pid,'--out',"`"$script:video`"",'--eye','right','--seconds',$Seconds,'--fps',30,'--stop-file',"`"$script:stop`"")
    $script:record=Start-Process python.exe -ArgumentList $recordArgs -WindowStyle Hidden -PassThru
    for ($i=0;$i -lt 70 -and !(Test-Path -LiteralPath ([IO.Path]::ChangeExtension($script:video,'.ready.json')));++$i) {
        if ($script:record.HasExited) { throw 'Right-eye recorder exited during setup' }
        Start-Sleep -Milliseconds 150
    }
}

function Stop-Proof {
    if($privateQA){return}
    if ($script:record -and !$script:record.HasExited) {
        Set-Content -LiteralPath $script:stop -Value stopped -Encoding ascii
        if (!$script:record.WaitForExit(10000)) { throw 'Right-eye capture did not close' }
    }
    Send-XR 'video off'
}

function Aim-WorkshopPalm([int]$Hand, [double[]]$Target, [string]$Track='', [int]$Attempts=4) {
    $side = if ($Hand) {'r'} else {'l'}
    for ($i=0; $i -lt $Attempts; ++$i) {
        $state = Get-Content -LiteralPath "$script:Session\state.json" -Raw | ConvertFrom-Json
        $w = Workshop
        if ($Track) { $Target = $w.$Track }
        $palm = if ($Hand) {$w.palmR} else {$w.palmL}
        $current = if ($Hand) {$state.handR.pos} else {$state.handL.pos}
        $goal = for ($j=0; $j -lt 3; ++$j) {$current[$j] + $Target[$j] - $palm[$j]}
        if ($goal[1] -gt 1.65 -or $goal[2] -lt -.92) {throw 'Fixture target lies beyond a reasonable hand reach'}
        Send-XR ("hand {0} to grip {1:F4} {2:F4} {3:F4} 0 25 0 420" -f $side,$goal[0],$goal[1],$goal[2])
        Start-Sleep -Milliseconds 600
    }
}

if ($env:FC_WRIST_LAYOUT_QA -eq '1') {
    Send-Game @('player.SetWeaponOut 0','player.SetPos X 225','player.SetPos Y -275','player.SetPos Z 3457','player.SetAngle Z 0') | Out-Null
    Start-Sleep -Milliseconds 550
    Send-XR @('head pose 0 1.11 0 8 -29 0','hand l to grip -.07 .97 -.45 -12 47 152 1050','hand r to grip .26 .82 -.31 5 36 9 1050')
    Start-Sleep -Milliseconds 1250
    function Wrist-State { Get-Content "$script:Session\eyebot-arm-state.json" -Raw | ConvertFrom-Json }
    Start-Proof holster-layouts 48
    try {
        Send-XR 'hand r to grip -.045 .96 -.28 0 -15 0 420'
        Start-Sleep -Milliseconds 550
        Send-XR 'trigger r .96'
        Start-Sleep -Milliseconds 160
        Send-XR 'trigger r 0'
        Start-Sleep -Milliseconds 560
        Send-XR 'hand r to grip .26 .82 -.31 5 36 9 520'
        Start-Sleep -Milliseconds 650
        Send-XR 'click r press 170'
        Start-Sleep -Milliseconds 600
        Send-XR 'btn x press 170'
        Start-Sleep -Milliseconds 600
        Assert-Equal (Wrist-State).holsters 1 'Holsters opened on the Filthy Casuals Wrist-Boy tab'
        Send-XR @('head to 0 1.11 0 6 -32 0 850','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 1050','hand r to grip .269 .80 -.24 5 36 9 850')
        Start-Sleep -Milliseconds 1450
        for($j=0;$j -lt 4;++$j){Send-XR 'click r press 110'; Start-Sleep -Milliseconds 220}
        Send-XR 'btn a press 150'
        Start-Sleep -Milliseconds 430
        Send-XR 'click r press 130'
        Start-Sleep -Milliseconds 360
        $items=@('Weap10mmPistol','WeapNV9mmPistol','WeapLaserPistol')
        $expected=@(0x434F,0xE3778,0x4335)
        for($i=0;$i -lt 3;++$i) {
            if($i) {
                for($j=0;$j -lt 4;++$j){Send-XR 'click r press 110'; Start-Sleep -Milliseconds 230}
                Send-XR 'btn a press 170'
                Start-Sleep -Milliseconds 400
            }
            Assert-Equal (Wrist-State).profile $i "Wrist-Boy selects profile $($i+1)"
            Send-XR 'click r press 130'
            Start-Sleep -Milliseconds 300
            Send-XR 'btn a press 170'
            Start-Sleep -Milliseconds 720
            $flag=(Wrist-State).holsterState
            Assert-Equal (($flag -shr 12) -band 3) $i "Wrist-Boy loads profile $($i+1) live"
            Send-XR 'head to 0 1.11 0 0 -30 0 460'
            Start-Sleep -Milliseconds 700
            Write-Output ('Layout {0} positions: {1}' -f ($i+1),((Workshop).markers | ConvertTo-Json -Compress))
            Send-XR 'head to 0 1.11 0 6 -32 0 460'
            Start-Sleep -Milliseconds 620
            Send-Game @("player.AddItem $($items[$i]) 1 1", "SetHotkeyItem 1 $($items[$i])") | Out-Null
            Send-XR 'click r press 130'
            Start-Sleep -Milliseconds 300
            Send-XR 'btn a press 170'
            Start-Sleep -Milliseconds 500
            Assert-Equal (((Wrist-State).holsterState -band (1 -shl $i)) -ne 0) $true "Wrist-Boy saves profile $($i+1)"
        }
        for($i=0;$i -lt 3;++$i) {
            for($j=0;$j -lt 4;++$j){Send-XR 'click r press 110'; Start-Sleep -Milliseconds 210}
            Send-XR 'btn a press 130'
            Start-Sleep -Milliseconds 230
            Send-XR 'click r press 110'
            Start-Sleep -Milliseconds 240
            Send-XR 'btn a press 130'
            Start-Sleep -Milliseconds 500
            Assert-Equal (Get-Native 'GetHotkeyItem 1') $expected[$i] "Profile $($i+1) restores its own weapon"
            Send-XR 'click r press 110'
            Start-Sleep -Milliseconds 240
        }
        for($j=0;$j -lt 2;++$j){Send-XR 'click r press 110'; Start-Sleep -Milliseconds 220}
        Send-XR 'btn a press 150'
        Start-Sleep -Milliseconds 430
        Send-XR 'click r press 110'
        Start-Sleep -Milliseconds 300
        Assert-Equal (Wrist-State).holsterRow 5 'Grip movement has its own settings row'
        Send-XR 'btn a press 150'
        Start-Sleep -Milliseconds 430
        Assert-Equal (((Wrist-State).holsterState -band 0x20) -ne 0) $true 'Grip movement is locked'
        Send-XR 'btn a press 150'
        Start-Sleep -Milliseconds 430
        Assert-Equal (((Wrist-State).holsterState -band 0x20) -ne 0) $false 'Grip movement is unlocked'
        Send-XR 'btn x press 170'
        Start-Sleep -Milliseconds 600
        Assert-Equal (Wrist-State).holsters 0 'Eyebot remains available in its own subtab'
        Send-XR 'btn b press 170'
        Start-Sleep -Milliseconds 400
    } finally {Stop-Proof}
    return
}

if ($env:FC_HOLSTERS_MOVE -eq '1') {
    Send-XR 'head to 0 1.1 0 0 -22 0 650'
    Start-Sleep -Milliseconds 800
    Start-Proof holsters-place 64
    try {
        foreach ($i in 0..7) {
            $w=Workshop
            $point=$w.markers[$i]
            if (!$point -or ($point -join ',') -eq '0,0,0') {throw "Native slot $($i+1) has no exposed marker"}
            Aim-WorkshopPalm 1 $point '' 1
            Send-XR 'grip r 1'
            Start-Sleep -Milliseconds 3230
            $final=@($point[0],$point[1],($point[2]-.090))
            Aim-WorkshopPalm 1 $final '' 1
            Send-XR 'grip r 0'
            Start-Sleep -Milliseconds 410
            $changed=(Workshop).markers[$i]
            Write-Output ('native slot {0} depth {1:F3} -> {2:F3}' -f ($i+1),$point[2],$changed[2])
        }
    } finally {Stop-Proof}
    return
}

if ($env:FC_HOLSTERS_ONLY -eq '1') {
    $slot=0
    foreach ($name in @('Weap10mmPistol','WeapNV9mmPistol','WeapNVVarmintRifle','WeapNV357Revolver','WeapNVCowboyRepeater','WeapLaserPistol','WeapNVSilenced22Pistol','WeapNVSingleShotgun')) {
        ++$slot
        Send-Game @("player.AddItem $name 1 1", "SetHotkeyItem $slot $name") | Out-Null
    }
    Send-Game 'CloseAllMenus' | Out-Null
    Ensure-PoolGameplay
    Send-XR 'head to 0 1.1 0 0 -28 0 700'
    Start-Sleep -Milliseconds 900
    $w=Workshop
    Write-Output ($w | ConvertTo-Json -Depth 4 -Compress)
    $name=if($env:FC_HOLSTERS_HIDDEN -eq '1'){'holsters-hidden'}else{'holsters-preview'}
    Start-Proof $name 36
    try {
        $slots=@(0,1,3,4,5,6,7,2)
        foreach($i in $slots) {
            $w=Workshop
            $point=$w.markers[$i]
            if ($point -and ($point -join ',') -ne '0,0,0') {
                if ($i -eq 0) {
                    # Let the first preview clear the fingers before drawing it.
                    $peek=@(($point[0]-.015),($point[1]-.045),($point[2]+.10))
                    Aim-WorkshopPalm 1 $peek '' 1
                    $display=Workshop
                    Write-Output ('glass {0}, weapon width {1}, center {2}' -f $display.previewGlass,$display.previewWidth,($display.previewCenter -join ','))
                    Start-Sleep -Milliseconds 230
                }
                Aim-WorkshopPalm 1 $point '' 1
            }
            else {
                $positions=@('0 .99 -.46','-.125 .928 -.46','.125 .928 -.46','0 .852 -.46','-.12 .768 -.46','.12 .768 -.46','-.063 .694 -.46','.063 .694 -.46')
                Send-XR "hand r to grip $($positions[$i]) 0 35 0 460"
                Start-Sleep -Milliseconds 590
            }
            Write-Output ('slot {0}, preview {1}' -f ($i+1),(Workshop).previewSlot)
            Start-Sleep -Milliseconds 300
            Send-XR 'grip r 1'
            Start-Sleep -Milliseconds 560
            $equipped=Get-Native 'player.GetEquippedObject 5'
            $wanted=Get-Native ('GetHotkeyItem ' + ($i+1))
            Write-Output ('native slot {0} equipped {1:X8}, expected {2:X8}' -f ($i+1),$equipped,$wanted)
            Send-XR 'grip r 0'
            Start-Sleep -Milliseconds 340
        }
    } finally {Stop-Proof}
    return
}

if ($privateQA -or !(Test-Path -LiteralPath "$script:Repo\work\physical-workshop\holsters.mp4")) {
    Send-XR 'head to 0 1.10 0 0 -25 0 700'
    Start-Sleep -Milliseconds 850
    Start-Proof holsters 16
    try {
        foreach ($point in @('0 .96 -.46','-.13 .91 -.46','0 .82 -.46','.12 .74 -.46','0 .68 -.46','-.12 .74 -.46','0 .82 -.46','.13 .91 -.46','0 .96 -.46')) {
            Send-XR "hand r to grip $point 0 38 0 430"
            Start-Sleep -Milliseconds 530
        }
    } finally { Stop-Proof }
}
Park-Hands

$robotId = [int32](Get-Native 'player.PlaceAtMe NVCompanionEdE 1')
$robot = '{0:X8}' -f $robotId
Send-Game @("$robot.Enable", "$robot.MoveTo player 0 41 -39", "$robot.SetAngle Z 0", "$robot.SetRestrained 1", "$robot.SetAV Aggression 0", "$robot.StopCombat", 'set NVDLC04GenericPerkQuest.nCamaraderERank to 1') | Out-Null
$bench = '{0:X8}' -f [int32](Get-Native 'player.PlaceAtMe WorkBench 1')
Send-Game @("$bench.MoveTo player 34 5 32", "$bench.SetAngle Z 0", 'player.RemoveItem Weap10mmPistol 18 1', 'player.AddItemHealthPercent Weap10mmPistol 1 .30', 'player.EquipItemAlt Weap10mmPistol 0 1', 'player.SetWeaponOut 1') | Out-Null
Start-Sleep -Milliseconds 750
Send-Game @('CloseAllMenus') | Out-Null
Ensure-PoolGameplay
Send-Game 'sc_weapons' | Out-Null
Start-Sleep -Milliseconds 420
Send-Game 'sc_pick 0000434F' | Out-Null
Start-Sleep -Milliseconds 2600
$w=Workshop
$w | ConvertTo-Json -Depth 3 -Compress | Write-Output
Assert-Equal $w.robot ([uint32]([int64]$robotId -band 0xffffffffL)) 'Workshop sees the live ED-E reference'
Assert-Equal ($w.bench -gt 0) $true 'Workshop sees a loaded native workbench'
$log=Send-Game 'expr player.GetEquippedItemRef 5'
$log | Select-Object -Last 3 | Write-Output
Assert-Equal ((Get-Native 'player.GetEquippedItemRef 5') -ne 0) $true 'Exact equipped inventory reference can be resolved'
Write-Output ('armed={0}, rank={1}, native hand={2}' -f (Get-Native 'player.IsWeaponOut'),(Get-Native 'NVDLC04GenericPerkQuest.nCamaraderERank'),(Get-Addon).nativeWeaponHand)

$approach = (Workshop).robotAt
Aim-WorkshopPalm 1 $approach 'robotAt'
$w = Workshop
$w | ConvertTo-Json -Depth 5 | Write-Output
Assert-Equal (($w.canAccept -band 2) -ne 0) $true 'Right-hand offer is in ED-E reach'
Start-Proof ede 20
try {
    Send-XR 'btn a press 200'
    Start-Sleep -Milliseconds 650
    $w = Workshop
    Write-Output ('offer inputs {0}, offers {1}, drops {2}, job {3}, grippers {4}' -f $w.primarySamples,$w.offers,$w.drops,$w.job,$w.arms)
    Assert-Equal ($w.job -gt 0 -and $w.jobRobot -eq 1 -and $w.arms -eq 1) $true 'ED-E takes the exact world weapon with articulated grippers'
    $offered = $w.job
    Start-Sleep -Milliseconds 900
    $w = Workshop
    Assert-Equal $w.lastWeapon $offered 'ED-E repairs the same reference he accepted'
    Assert-Equal ($w.after -gt $w.before) $true 'ED-E improves condition'
    Aim-WorkshopPalm 1 $w.weaponAt
    Send-XR 'grip r 1'
    Start-Sleep -Milliseconds 650
    Assert-Equal (Workshop).grab $offered 'The same repaired weapon returns to native grip'
    Send-XR 'hand r to grip .26 .80 -.30 0 22 0 700'
    Start-Sleep -Milliseconds 950
} finally { Stop-Proof }

Pool-Look (Workshop).benchAt 800
Start-Proof bench 28
try {
    Aim-WorkshopPalm 1 (Workshop).benchAt
    Assert-Equal ((Workshop).target -ne 0) $true 'The held firearm reaches the workbench receiver'
    Send-XR 'grip r 0'
    Start-Sleep -Milliseconds 650
    Assert-Equal (Workshop).job $offered 'Workbench accepts the same firearm from native grip'
} finally { Stop-Proof }

function Place-Ingredient([string]$EditorID) {
    Send-XR 'grip r 0'
    Send-XR 'hand r to grip .18 .97 -.38 0 20 0 420'
    Start-Sleep -Milliseconds 550
    $object=[int32](Get-Native "player.PlaceAtMe $EditorID 1")
    $key='{0:X8}' -f $object
    $unsigned=[uint32]([int64]$object -band 0xffffffffL)
    foreach ($lift in @(3.0,5.0,1.0)) {
        Send-XR 'grip r 0'
        Start-Sleep -Milliseconds 150
        $world=(Workshop).worldPalmR
        Send-Game @(('{0}.SetCollProp "*" 8 4' -f $key),
                    ('{0}.SetPosEx {1:F4} {2:F4} {3:F4}' -f $key,$world[0],$world[1],($world[2]+$lift)),
                    ('{0}.SetCollProp "*" 8 3' -f $key)) | Out-Null
        Send-XR 'grip r 1'
        Start-Sleep -Milliseconds 450
        if ((Workshop).grab -eq $unsigned) { break }
    }
    Assert-Equal (Workshop).grab $unsigned "Native hand takes $EditorID"
    Aim-WorkshopPalm 1 (Workshop).benchAt
    Assert-Equal ((Workshop).target -ne 0) $true "The held $EditorID reaches the workbench"
    Send-XR 'grip r 0'
    Start-Sleep -Milliseconds 450
    return $unsigned
}

Send-Game 'player.SetAV Repair 50' | Out-Null
Start-Proof craft 55
try {
    foreach ($name in @('SpareParts','SpareParts','ScrapElectronics','Wrench01','WonderGlue','DuctTape')) {
        Place-Ingredient $name | Out-Host
    }
    Assert-Equal @((Workshop).parts|Where-Object {$_ -ne 0}).Count 6 'Six physical ingredient references are secured on the bench'
    Send-XR 'btn a press 180'
    Start-Sleep -Milliseconds 950
    Assert-Equal ((Workshop).product -ne 0) $true 'The six real ingredients produce a native repair kit'
    Assert-Equal @((Workshop).parts|Where-Object {$_ -ne 0}).Count 0 'Crafting clears the physical ingredient tray'
} finally { Stop-Proof }
Place-Ingredient 'NVRepairKit' | Out-Host
Start-Proof repair 12
try {
    Send-XR 'btn a press 180'
    Start-Sleep -Milliseconds 950
    $w=Workshop
    Assert-Equal $w.lastWeapon $offered 'Repair station updates the original firearm'
    Assert-Equal ($w.after -gt $w.before) $true 'Repair station improves condition'
    Assert-Equal $w.kit 0 'The physical repair kit is spent'
} finally { Stop-Proof }
