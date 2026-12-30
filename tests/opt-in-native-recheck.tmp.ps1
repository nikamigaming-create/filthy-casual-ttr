. "$PSScriptRoot\runtime-helpers.ps1"
$start=[datetime]::UtcNow
$stateFile=Join-Path $script:Session 'wrist-settings-state.json'
function Page {
    for($i=0;$i -lt 10;$i++){
        try {
            if ((Get-Item -LiteralPath $stateFile).LastWriteTimeUtc -gt $start){
                return (Get-Content -LiteralPath $stateFile -Raw | ConvertFrom-Json)
            }
        }catch{}
        Start-Sleep -Milliseconds 40
    }
}
function Button([int]$id){
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id)|Out-Null
    Start-Sleep -Milliseconds 180
}
function Row([string]$name){
    $p=Page
    $row=[array]::IndexOf(@($p.labels),$name)
    if($row -lt 0){throw "Missing $name on $($p.title): $($p.labels -join ', ')"}
    if ($p.onArm){
        for($i=0;$i -lt $p.count -and (Page).selected -ne $row;$i++){
            Send-XR 'click r press 160'
            Start-Sleep -Milliseconds 340
        }
        Assert-Equal (Page).selected $row "Wrist selection reached $name"
        Send-XR 'btn a press 165'
        Start-Sleep -Milliseconds 370
    }else{
        for($i=0;$i -lt $p.count;$i++){
            $p=Page
            $first=[Math]::Max(0,[Math]::Min([int]$p.selected-2,[int]$p.count-5))
            if($row -ge $first -and $row -lt $first+5){
                Button (7120+$row-$first)
                return
            }
            if($row -lt $first){Button 7117}else{Button 7118}
        }
        throw "Cannot scroll to $name"
    }
}
function Open-Features {
    Send-Game 'TogglePipBoy 1002'|Out-Null
    Start-Sleep -Milliseconds 850
    Button 7101
    Button 7125
    Assert-Equal (Page).title 'GENERAL SETTINGS' 'Native Pip-Boy has the General page'
    Row 'Features'
}
function Change-Empties {
    for($i=0;$i -lt 12 -and (Page).labels -notcontains 'Throwable empty bottles';$i++){Row 'Next page'}
    Row 'Throwable empty bottles'
    Row 'Apply changes'
    Assert-Equal (Page).title 'GENERAL SETTINGS' 'Feature changes applied on the native screen'
    Send-Game 'CloseAllMenus' | Out-Null
    Start-Sleep -Milliseconds 600
}
function Drink([bool]$wantEmpty) {
    Send-Game 'player.AddItem 00032C75 1'|Out-Null
    $before=Get-Native 'player.GetItemCount 0005B6CE'
    $count=Get-Native 'player.GetItemCount 00032C75'
    Send-Game 'player.EquipItem 00032C75'|Out-Null
    Start-Sleep -Milliseconds 850
    Assert-Equal (Get-Native 'player.GetItemCount 00032C75') ($count-1) 'Native inventory consumed one bottle'
    Assert-Equal (Get-Native 'player.GetItemCount 0005B6CE') ($before+[int]$wantEmpty) 'Only enabled bottle replacement produces an empty'
}
Send-XR @('capture off','input clear','profile touch')
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game 'CloseAllMenus'|Out-Null
Park-Hands
$original=[int](Get-Addon).featureMask
Assert-Equal (Get-Addon).featureMenu $false 'Configured save starts without a setup popup'
$enabled=[bool]($original -band 4096)
Open-Features
Change-Empties
Assert-Equal ([int](Get-Addon).featureMask) ($original -bxor 4096) 'One feature changed and every other switch kept its value'
Drink (!$enabled)
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game 'CloseAllMenus' | Out-Null
Assert-Equal ([int](Get-Addon).featureMask) ($original -bxor 4096) 'Feature choice survived save reload'
Open-Features
Change-Empties
Assert-Equal ([int](Get-Addon).featureMask) $original 'Restored original feature state on the native page'
Drink $enabled