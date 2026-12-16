. "$PSScriptRoot/runtime-helpers.ps1"
function Page { Get-Content "$script:Session/wrist-settings-state.json" -Raw|ConvertFrom-Json }
function Grip { Send-XR 'grip r 1';Start-Sleep -Milliseconds 180;Send-XR 'grip r 0';Start-Sleep -Milliseconds 390 }
function Tab([int]$id){
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id)|Out-Null
    Start-Sleep -Milliseconds 250
}
function Check-Voice([int]$onArm){
    $p=Page
    Assert-Equal $p.title 'ROBCO VOICE TERMINAL' 'Native Voice tab owns display'
    Assert-Equal $p.onArm $onArm 'Voice on requested device'
    Assert-Equal $p.firstValue 'TALK' 'Microphone idle'
}
Send-Game @('CloseAllMenus','player.SetWeaponOut 0')|Out-Null
Park-Hands
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 400
for($i=0;$i -lt 6;$i++){Grip;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
Send-XR 'trigger r 0'
for($i=0;$i -lt 9 -and (Page).title -ne 'ROBCO VOICE TERMINAL';$i++){Grip}
Check-Voice 1
Send-XR @('head to 0 1.11 0 6 -32 0 700','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
Start-Sleep -Milliseconds 1200
Check-Voice 1
Save-Eyes 'voice-idle-wrist'|Out-Host
$sessionPid=(Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json).pid
$stem=Join-Path "$script:Repo/evidence" "voice-idle-$sessionPid"
$recorder=$null
try{
    Send-XR 'video on'
    $recorder=Start-Process python.exe -ArgumentList @(("`"$PSScriptRoot/record-eyes.py`""),'--pid',$sessionPid,'--eye','right','--fps',24,'--seconds',10,'--out',("`"$stem.mp4`"")) -WindowStyle Hidden -PassThru
    $deadline=[datetime]::UtcNow.AddSeconds(14)
    while(!(Test-Path -LiteralPath "$stem.ready.json")){
        if($recorder.HasExited -or [datetime]::UtcNow -gt $deadline){throw 'Voice final-eye recording did not start'}
        Start-Sleep -Milliseconds 120
    }
    Start-Sleep -Milliseconds 2900
    Park-Hands
    Send-Game 'TogglePipBoy 1002'|Out-Null;Start-Sleep -Milliseconds 740
    Tab 7101;Tab 7127
    Check-Voice 0
    if(!$recorder.WaitForExit(14000) -or $recorder.ExitCode -ne 0){throw 'Voice final-eye recording failed'}
    Check-Voice 0
    Save-Eyes 'voice-idle-pipboy'|Out-Host
    $meta=Get-Content "$stem.json" -Raw|ConvertFrom-Json
    Assert-Equal $meta.eye right 'Voice recording uses the final composited right eye'
    Assert-Equal (($meta.encodedFrames-$meta.repeatedFrames) -ge 100) $true 'Voice recording contains at least 100 distinct eye frames'
    Write-Output "Voice film: $stem.mp4"
}finally{
    if($recorder -and !$recorder.HasExited){$recorder.Kill()}
    Send-XR 'video off';Send-Game 'CloseAllMenus'|Out-Null
}
