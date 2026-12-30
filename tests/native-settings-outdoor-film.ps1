. "$PSScriptRoot\runtime-helpers.ps1"

$film=Join-Path $script:Repo 'work\native-settings-outdoor'
New-Item -ItemType Directory -Force $film|Out-Null
$frameFile=Join-Path $script:Session 'wrist-settings-state.json'
$stop=Join-Path $film 'stop.txt'
$ready=Join-Path $film 'settings-outdoor-right.ready.json'
$wristOnly=$env:FC_NATIVE_WRIST_ONLY -eq '1'
Remove-Item -LiteralPath $frameFile,$stop,$ready -ErrorAction SilentlyContinue

function Device {
    for($i=0;$i -lt 16;++$i){
        try{return Get-Content -LiteralPath $frameFile -Raw | ConvertFrom-Json}
        catch{Start-Sleep -Milliseconds 100}
    }
    throw 'The current Filthy Casuals page did not report'
}
function Tap([string]$Button){Send-XR "btn $Button press 160";Start-Sleep -Milliseconds 300}
function Stick([int]$Direction){
    Send-XR "stick r 0 $Direction"
    Start-Sleep -Milliseconds 130
    Send-XR 'stick r center'
    Start-Sleep -Milliseconds 160
}
function Select-Row([int]$Row){
    $d=Device
    $down=($Row-$d.selected+$d.count)%$d.count
    $up=$d.count-$down
    $n=[Math]::Min($down,$up)
    $direction=if($down -le $up){-1}else{1}
    for($i=0;$i -lt $n;++$i){Stick $direction}
    Assert-Equal (Device).selected $Row 'The requested row is highlighted'
}
function Native-Button([int]$Button){
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $Button)|Out-Null
    Start-Sleep -Milliseconds 410
}
function Choose([int]$Row){
    Select-Row $Row
    if((Device).onArm){Tap 'a'}else{
        $d=Device
        $first=[Math]::Min([Math]::Max(0,$d.selected-2),[Math]::Max(0,$d.count-5))
        Native-Button (7120+$Row-$first)
    }
}
function Back {if((Device).onArm){Tap 'b'}else{Native-Button 7116}}
function Mark([string]$Name,[int]$Page=-1,[int]$Milliseconds=3200){
    if($Page -ge 0){Assert-Equal (Device).page $Page "$Name is open"}
    $qpc=[Diagnostics.Stopwatch]::GetTimestamp()/[double][Diagnostics.Stopwatch]::Frequency
    $script:markers.Add([ordered]@{seconds=$qpc-$script:firstFrame;name=$Name})
    $script:markers|ConvertTo-Json|Set-Content -LiteralPath "$film/timeline.json" -Encoding utf8
    Write-Output "CAPTURE: $Name"
    Start-Sleep -Milliseconds $Milliseconds
}
function Walk-Settings([string]$DeviceName){
    Mark "$DeviceName General Settings" 9
    $old=(Device).firstValue
    Choose 0
    Assert-Equal ((Device).firstValue -ne $old) $true 'Reload mode changes on this device'
    Mark "$DeviceName Reload Mode" 9
    Choose 0
    foreach($entry in @(@(1,1,'Seated Height'),@(2,2,'Sprint'),@(3,3,'Wrist Flashlight'),@(4,6,'Hands and Walking'),@(5,10,'Features 1'),@(6,11,'Controller Mapping'))){
        Choose $entry[0]
        Mark "$DeviceName $($entry[2])" $entry[1]
        if($entry[1] -eq 3){Choose 5;Mark "$DeviceName Lamp Position" 4;Back}
        if($entry[1] -eq 6){Choose 0;Mark "$DeviceName Hands" 7;Back;Choose 1;Mark "$DeviceName Walking" 8;Back}
        if($entry[1] -eq 10){
            for($i=2;$i -le 5;++$i){Choose 6;Mark "$DeviceName Features $i" 10}
            Select-Row 5
            Mark "$DeviceName Apply Features" 10
        }
        Back
        Assert-Equal (Device).page 9 'The next category starts from General Settings'
    }
    if((Device).count -gt 7){Choose 7;Mark "$DeviceName World Lighting" 5;Back}
}

Send-XR @('capture off','pace free 60','input clear','profile touch','head pose 0 1.10 0 0 -12 0','btn a press 180')
Send-Game 'load FC_Vehicles_Stocked'|Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 3 -and (Get-Addon).menu;++$i){Tap 'a'}
Park-Hands
Send-Game @('tgm','tcai','player.SetWeaponOut 0','set GameHour to 11','cow WastelandNV -14 -20')|Out-Null
Start-Sleep -Seconds 4
Send-Game 'player.SetPosEx -56000 -79000 6000'|Out-Null
Start-Sleep -Seconds 3

Send-XR 'video on'
$state=Get-Content -LiteralPath "$script:Session/state.json" -Raw|ConvertFrom-Json
$script:markers=[Collections.Generic.List[object]]::new()
$argsList=@("`"$PSScriptRoot\record-eyes.py`"",'--pid',$state.pid,'--out',"`"$film\settings-outdoor-right.mp4`"",'--seconds',180,'--fps',30,'--eye','right','--audio','--stop-file',"`"$stop`"")
$record=Start-Process python.exe -ArgumentList $argsList -WindowStyle Hidden -PassThru
try{
    for($i=0;$i -lt 45 -and !(Test-Path -LiteralPath $ready);++$i){
        if($record.HasExited){throw 'Right-eye recorder stopped before the first world frame'}
        Start-Sleep -Milliseconds 200
    }
    if(!(Test-Path -LiteralPath $ready)){throw 'The submitted right eye did not reach the encoder'}
    $script:firstFrame=(Get-Content -LiteralPath $ready -Raw|ConvertFrom-Json).startQpcSeconds
    Mark 'Outdoor view' -1 1800
    if(!$wristOnly){
    Send-Game 'TogglePipBoy 1002'|Out-Null
    Start-Sleep -Milliseconds 900
    Assert-Equal (Get-Native 'GetActiveMenuMode') 1002 'The large Pip-Boy is open outdoors'
    Native-Button 7101
    Assert-Equal (Device).onArm 0 'Filthy Casuals is inside the large native Pip-Boy'
    Save-Eyes 'native-settings-outdoor-pip'|Out-Host
    Walk-Settings 'Pip-Boy'
    Back
    Send-Game 'TogglePipBoy 1002'|Out-Null
    Start-Sleep -Milliseconds 600
    Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Native Pip-Boy is fully closed'
    }

    Send-XR @('head to 0 1.11 0 8 -29 0 620','hand l to grip -.07 .97 -.45 -12 47 152 850','hand r to grip -.045 .96 -.28 0 -15 0 750')
    Start-Sleep -Milliseconds 1080
    Send-XR 'hand r to grip .26 .82 -.31 5 36 9 560'
    Start-Sleep -Milliseconds 620
    Mark 'Stock Wrist-Boy' -1 1700
    Send-XR 'click r press 170';Start-Sleep -Milliseconds 620
    $open=if(Test-Path -LiteralPath $frameFile){((Device).onArm -eq 1)}else{$false}
    if(!$open){
        Send-XR 'hand r to grip -.045 .96 -.28 0 -15 0 430';Start-Sleep -Milliseconds 580
        Send-XR 'trigger r .96';Start-Sleep -Milliseconds 160;Send-XR 'trigger r 0'
        Start-Sleep -Milliseconds 590
        Send-XR 'hand r to grip .26 .82 -.31 5 36 9 540';Start-Sleep -Milliseconds 660
        Mark 'Stock Wrist-Boy revealed' -1 1300
        Send-XR 'click r press 170';Start-Sleep -Milliseconds 680
    }
    Assert-Equal (Device).onArm 1 'Filthy Casuals is on the worn Wrist-Boy'
    Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'The outdoor world remains live while browsing'
    Send-XR @('head to 0 1.11 0 6 -32 0 850','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 1050')
    Start-Sleep -Milliseconds 1350
    Save-Eyes 'native-settings-outdoor-crt'|Out-Host
    $capture=Get-Content "$script:Repo/evidence/native-settings-outdoor-crt.json" -Raw|ConvertFrom-Json
    Assert-Equal $capture.layerCount 1 'The themed display is composed on the wrist mesh in the world eye'
    Walk-Settings 'Wrist-Boy'
    Tap 'x'
    Mark 'Wrist-Boy Holster Profiles'
    Tap 'x'
    Mark 'Wrist-Boy Eyebot Remote'
    Tap 'a'
    Start-Sleep -Milliseconds 700
    Send-XR @('stick l .37 .32','stick r .47 .11')
    Mark 'Eyebot pilot feed' -1 1600
    Send-XR @('stick l center','stick r center')
    Tap 'a'
    Mark 'Eyebot parked outside'
    Tap 'b'
    Park-Hands
    Mark 'Return to the outdoor world' -1 1200
}finally{
    Set-Content -LiteralPath $stop -Value 'stop' -Encoding ascii
    [void]$record.WaitForExit(10000)
    try{Send-XR 'video off'}catch{}
}
if(!$record.HasExited -or $record.ExitCode -ne 0){throw 'The final-eye video did not finish cleanly'}
$meta=Get-Content -LiteralPath "$film/settings-outdoor-right.json" -Raw|ConvertFrom-Json
Assert-Equal ($meta.encodedFrames/$meta.fps -ge $script:markers[-1].seconds) $true 'Full right-eye recording covers the last outdoor shot'
