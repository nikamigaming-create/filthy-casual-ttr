. "$PSScriptRoot\pool-equipment-helpers.ps1"
Load-PoolEquipment
Send-Game @('CloseAllMenus','player.SetPosEx 225 -275 3457','player.SetAngle Z 0') | Out-Null
$proofStart=[DateTime]::UtcNow
$failures=@()
function Page {
    $path=Join-Path $script:Session 'wrist-settings-state.json'
    if((Test-Path -LiteralPath $path) -and (Get-Item -LiteralPath $path).LastWriteTimeUtc -gt $proofStart){
        try { Get-Content -LiteralPath $path -Raw | ConvertFrom-Json } catch {}
    }
}
function Match {
    $path=Join-Path $script:Session 'pool-match-state.json'
    if((Test-Path -LiteralPath $path) -and (Get-Item -LiteralPath $path).LastWriteTimeUtc -gt $proofStart){
        try {Get-Content -LiteralPath $path -Raw | ConvertFrom-Json} catch {}
    }
}
function Grip {
    Send-XR 'grip r .99'
    Start-Sleep -Milliseconds 190
    Send-XR 'grip r 0'
    Start-Sleep -Milliseconds 430
}
function Button([int]$id){
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id) | Out-Null
    Start-Sleep -Milliseconds 375
}
foreach($s in 0..3){
    $claims=@('Wrong first ball awards ball in hand','A legal nine wins the rack','A fouled nine is respotted','A legal pot keeps the turn and advances the target')
    try {Assert-Equal (Get-Native ('Call (CompileScript "FCQAPoolNine.txt") '+$s)) 1 $claims[$s]}
    catch {$failures+=$_.Exception.Message;Write-Warning $_}
}
Send-Game 'Call (CompileScript "FilthyCasualPool/Start.txt") 4' | Out-Null
Start-Sleep -Milliseconds 1800
Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'A real nine-ball rack starts'
$m=Match
Assert-Equal $m.rules 1 'Nine-ball rules are active'
Assert-Equal $m.lowest 1 'One ball is first legal target'
Assert-Equal (@($m.balls | Where-Object {$_[4] -ne 0}).Count) 10 'Cue ball plus nine object balls on the cloth'
Assert-Equal $m.balls[9][0] 750 'Nine rests on the foot spot'
Save-Eyes 'pool-nine-rack' | Out-Host
try {
    Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
    Start-Sleep -Milliseconds 900
    Send-XR 'trigger r .99'
    for($i=0;$i -lt 5 -and (Page).title -ne 'GENERAL SETTINGS';++$i){Grip}
    Send-XR 'trigger r 0'
    Start-Sleep -Milliseconds 380
    Assert-Equal (Page).title 'GENERAL SETTINGS' 'The normal category gesture opens Filthy on the wrist'
    for($i=0;$i -lt 5 -and (Page).title -ne 'POOL';++$i){Grip}
    Assert-Equal (Page).title 'POOL' 'Right grip reaches the Pool subtab'
    Assert-Equal (Page).onArm 1 'Pool controls render on the Wrist-Boy'
    Assert-Equal (Page).count 8 'Match status, rack controls and options all appear'
    Send-XR @('head to 0 1.11 0 6 -32 0 700','hand l to grip .1695 1.0466 -.1768 -137.95 19.6 -167.1 850','hand r to grip .26 .74 -.31 5 36 9 850')
    Start-Sleep -Milliseconds 1000
    Save-Eyes 'pool-match-page-wrist' | Out-Host
} catch {$failures+=$_.Exception.Message;Write-Warning $_}
Park-Hands
Send-Game 'TogglePipBoy 1002' | Out-Null
Start-Sleep -Milliseconds 900
Button 7101
Button 7128
Assert-Equal (Page).onArm 0 'The full-size native Pip-Boy opens Pool'
Assert-Equal (Page).title 'POOL' 'The full-size device displays the Pool match page'
Assert-Equal (Page).labels[5] 'Shot mode' 'Both shot modes can be reached on the device'
Save-Eyes 'pool-match-page-full' | Out-Host
Button 7121
Button 7121
Button 7123
Button 7122
Start-Sleep -Milliseconds 3100
Assert-Equal (Match).rules 0 'Confirming the new rack switches to eight-ball practice'
Assert-Equal ((Match).generation -gt $m.generation) $true 'The new rack owns fresh match state'
if($failures){throw ($failures -join [Environment]::NewLine)}
