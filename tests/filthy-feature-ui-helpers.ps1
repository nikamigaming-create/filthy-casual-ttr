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
            if($privateQA){
                $n=7
                $first=if($p.title -like 'FILTHY / *'){7*[Math]::Floor([int]$p.selected/7)}else{[Math]::Max(0,[Math]::Min([int]$p.selected-3,[int]$p.count-7))}
            }else{
                $n=5
                $first=[Math]::Max(0,[Math]::Min([int]$p.selected-2,[int]$p.count-5))
            }
            if($row -ge $first -and $row -lt $first+$n){
                $slot=$row-$first
                if($slot -ge 5){Button (7145+$slot-5)}else{Button (7120+$slot)}
                return
            }
            if($row -lt $first){Button 7117}else{Button 7118}
        }
        throw "Cannot scroll to $name"
    }
}
function Open-General {
    Send-Game 'TogglePipBoy 1002'|Out-Null
    Start-Sleep -Milliseconds 850
    Button 7101
    if($privateQA){
        Button 7150
        Assert-Equal (Page).title 'FILTHY / QUICK' 'Private field menu opens on Quick'
        return
    }
    Button 7125
    Assert-Equal (Page).title 'GENERAL SETTINGS' 'Native Pip-Boy has the General page'
}
function Open-Features { Open-General; Row 'Features' }


function Set-BookGate([bool]$enabled) {
    if($privateQA){
        Send-Game 'CloseAllMenus'|Out-Null
        Start-Sleep -Milliseconds 550
        Open-General
        Button 7153
        if([bool]((Get-Addon).featureMask -band (1 -shl 22)) -ne $enabled){Row 'Controls book'}
        Send-Game 'CloseAllMenus'|Out-Null
        Start-Sleep -Milliseconds 550
        Assert-Equal ([bool]((Get-Addon).featureMask -band (1 -shl 22))) $enabled 'Book switch applied through Gear'
        return
    }
    Send-Game 'CloseAllMenus'|Out-Null
    Start-Sleep -Milliseconds 550
    Open-Features
    $pages=[int](((Page).title -split '/')[-1])
    for($i=1;$i -lt $pages -and (Page).labels -notcontains "Kupo's controls book";$i++){Row 'Next page'}
    $index=[array]::IndexOf(@((Page).labels),"Kupo's controls book")
    if($index -lt 0){throw 'Book feature switch is missing'}
    if(((Page).values[$index] -eq 'ON') -ne $enabled){Row "Kupo's controls book"}
    Row 'Apply changes'
    Send-Game 'CloseAllMenus'|Out-Null
    Start-Sleep -Milliseconds 550
    Assert-Equal ([bool]((Get-Addon).featureMask -band (1 -shl 22))) $enabled 'Book feature state applied through FILTHY'
}
