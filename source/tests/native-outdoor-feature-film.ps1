. "$PSScriptRoot\runtime-helpers.ps1"

$output=Join-Path $script:Repo 'work\native-outdoor-features'
New-Item -ItemType Directory -Force $output|Out-Null
$stop=Join-Path $output 'stop.txt'
$ready=Join-Path $output 'features-right.ready.json'
$trace=Join-Path $script:Session 'eyebot-export-status.json'
$export=Join-Path $script:Session 'eyebot-native-export.mp4'
Remove-Item -LiteralPath $stop,$ready,$trace,$export -ErrorAction SilentlyContinue

function Cue([string]$Name,[int]$Length=1000){
    $qpc=[Diagnostics.Stopwatch]::GetTimestamp()/[double][Diagnostics.Stopwatch]::Frequency
    $marks.Add([ordered]@{name=$Name;seconds=$qpc-$first})
    $marks|ConvertTo-Json|Set-Content "$output/timeline.json" -Encoding utf8
    Write-Output "CAPTURE: $Name"
    Start-Sleep -Milliseconds $Length
}
function Tap([string]$Button){Send-XR "btn $Button press 160";Start-Sleep -Milliseconds 300}
function Show-Wheel([string]$Hand){
    $other=if($Hand -eq 'r'){'l'}else{'r'}
    Send-XR @('input clear',"thumbrest $other on")
    Start-Sleep -Milliseconds 180
    Send-XR "thumbrest $Hand on"
    Start-Sleep -Milliseconds 110
    Send-XR "thumbrest $Hand off"
    Start-Sleep -Milliseconds 130
    Send-XR "thumbrest $Hand on"
    Start-Sleep -Milliseconds 250
    Assert-Equal (Get-Addon).openHand $(if($Hand -eq 'r'){1}else{0}) 'The live selector opened'
    Cue $(if($Hand -eq 'r'){'Weapon wheel'}else{'Consumable wheel'}) 3500
    Send-XR 'input clear'
    Tap 'b'
}
function Camera([string]$Action){
    Send-Game ('Call ({{ref device}} => DispatchEvent "RobCo:Eyebot{0}" (ar_Map "device"::device)) (GetFormFromMod "RobCo Eyebot.esp" "000802")' -f $Action)|Out-Null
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
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Outdoor demonstration starts in gameplay'

Send-XR 'video on'
$state=Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json
$marks=[Collections.Generic.List[object]]::new()
$argsList=@("`"$PSScriptRoot\record-eyes.py`"",'--pid',$state.pid,'--out',"`"$output\features-right.mp4`"",'--seconds',75,'--fps',30,'--eye','right','--audio','--stop-file',"`"$stop`"")
$record=Start-Process python.exe -ArgumentList $argsList -WindowStyle Hidden -PassThru
try{
    for($i=0;$i -lt 45 -and !(Test-Path -LiteralPath $ready);++$i){if($record.HasExited){throw 'Final-eye recorder stopped'};Start-Sleep -Milliseconds 200}
    $first=(Get-Content -LiteralPath $ready -Raw|ConvertFrom-Json).startQpcSeconds
    Cue 'Outside in gameplay'
    foreach($hand in 'r','l'){try{Show-Wheel $hand}catch{Write-Warning $_;Send-XR 'input clear';Tap 'b'}}
    Cue 'Walking to sprint' 250
    Send-XR 'stick l 0 .42';Start-Sleep -Milliseconds 1060
    Send-XR 'stick l 0 1';Start-Sleep -Milliseconds 3150
    Send-XR 'stick l center';Start-Sleep -Milliseconds 700

    $camera='(GetFormFromMod "RobCo Eyebot.esp" "000802")'
    $x=(Get-Native 'player.GetPos X')+215
    $y=Get-Native 'player.GetPos Y'
    $z=(Get-Native 'player.GetPos Z')+92
    Send-Game @("Call ({ref eye} => eye.SetPos X $x) $camera","Call ({ref eye} => eye.SetPos Y $y) $camera",
        "Call ({ref eye} => eye.SetPos Z $z) $camera","Call ({ref eye} => eye.SetAngle Z 90) $camera")|Out-Null
    Camera Place
    Camera Stay
    Camera Snap
    Camera Record
    Cue 'Eyebot records the player outdoors' 600
    Send-XR @('head to .015 1.11 -.02 -16 -3 0 900','hand r to grip .25 1.22 -.32 5 69 -48 980')
    Start-Sleep -Milliseconds 1100
    Send-XR 'hand r to grip .18 1.21 -.34 -10 66 -27 800'
    Start-Sleep -Milliseconds 870
    Send-XR 'hand r to grip .24 1.19 -.32 6 66 -48 820'
    Start-Sleep -Milliseconds 900
    Send-XR 'hand r to grip .24 .78 -.22 -8 38 11 850'
    Start-Sleep -Milliseconds 930
    Camera Recall
    Camera Save
    $until=[DateTime]::UtcNow.AddSeconds(22)
    while(!(Test-Path -LiteralPath $trace) -and [DateTime]::UtcNow -lt $until){Start-Sleep -Milliseconds 240}
    if(Test-Path -LiteralPath $trace){
        $result=Get-Content $trace -Raw|ConvertFrom-Json
        Assert-Equal $result.status 0 'Eyebot exported the current outdoor take'
        Assert-Equal $result.frames $result.restoredFrames 'Eyebot restored the world following every exported frame'
        Copy-Item -LiteralPath $export "$output/eyebot-current.mp4" -Force
    }
}finally{
    Set-Content -LiteralPath $stop -Value 'stop' -Encoding ascii
    [void]$record.WaitForExit(10000)
    try{Send-XR 'video off'}catch{}
}
if(!$record.HasExited -or $record.ExitCode -ne 0){throw 'First-person outdoor feature take did not finish cleanly'}
