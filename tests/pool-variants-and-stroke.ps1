. "$PSScriptRoot\pool-equipment-helpers.ps1"
$failures=@()
try { & "$PSScriptRoot\pool-equipped-shot.ps1" -Record }
catch {$failures+=$_.Exception.Message;Write-Warning $_}
Load-PoolEquipment
Send-Game @('CloseAllMenus','player.SetPosEx 225 -275 3457','player.SetAngle Z 0') | Out-Null
try {
    foreach($s in 0..4){
        $claims=@('Red scores one and opens a colour','Pink scores six and is respotted','Black on red gives seven to opponent','Final black decides the frame on points','Yellow stays down in colour clearance')
        try { Assert-Equal (Get-Native ('Call (CompileScript "FCQAPoolSnooker.txt") '+$s)) 1 $claims[$s] }
        catch {
            $failures+=$_.Exception.Message; Write-Warning $_
            $detail=Get-Native ('Call (CompileScript "FCQAPoolSnooker.txt") '+($s+10))
            Write-Output "Snooker case $s score/turn/ball diagnostics $detail"
        }
    }
    $before=[DateTime]::UtcNow
    for($i=0;$i -lt 4 -and (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') -eq 0;++$i){
        Ensure-PoolGameplay
        Send-Game 'Call (CompileScript "FilthyCasualPool/Start.txt") 8' | Out-Null
        Start-Sleep -Milliseconds 1200
    }
    if((Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') -eq 0){
        foreach($condition in @('GetActiveMenuMode','Player.IsInCombat','Player.IsWeaponOut','Player.GetDead','Call (CompileScript "FilthyCasualPool/EquipmentInit.txt")','Call (CompileScript "FilthyCasualPool/EquipmentValidate.txt")')){
            $result=Get-Native $condition
            Write-Output "Start check $condition = $result"
        }
    }
    Assert-Equal (Get-Native 'PlayerRef.AuxVarGetFlt "*_FC_PoolActive"') 1 'Six-red snooker starts on the saloon table'
    $state=Join-Path $script:Session 'pool-match-state.json'
    Assert-Equal ((Get-Item $state).LastWriteTimeUtc -ge $before) $true 'Snooker snapshot belongs to the new rack'
    $m=Get-Content $state -Raw | ConvertFrom-Json
    Assert-Equal $m.rules 2 'Saloon six-red rules active'
    Assert-Equal (@($m.balls | Where-Object {$_[4] -ne 0}).Count) 13 'White, six reds and six colours are on the cloth'
    Send-XR @('head to 0 1.16 0 0 -35 0 700','hand l to grip -.31 .64 -.16 0 0 0 600','hand r to grip .31 .64 -.16 0 0 0 600')
    Start-Sleep -Milliseconds 950
    Save-Eyes 'pool-six-red-rack' | Out-Host
} catch {$failures+=$_.Exception.Message;Write-Warning $_}
if($failures){throw ($failures -join [Environment]::NewLine)}
