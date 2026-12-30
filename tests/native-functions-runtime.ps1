. "$PSScriptRoot\runtime-helpers.ps1"
Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
Start-Sleep -Seconds 6
foreach ($domain in 'Eyebot','Radio','Player','Voice','Wrist') {
    $root = if ($domain -in @('Radio','Player')) {"$script:Repo/native-scripts/FilthyCasual/$domain"} else {"$script:Repo/eyebot/scripts/$domain"}
    foreach ($file in Get-ChildItem -LiteralPath $root -Filter '*.txt') {
        $id=Get-Native ('CompileScript "FilthyCasual/'+$domain+'/'+$file.Name+'"')
        Assert-Equal ($id -ne 0) $true ("Installed GECK function resolves: "+$domain+'/'+$file.BaseName)
    }
}
$stockCount=Get-Native 'player.GetItemCount Stimpak'
Assert-Equal (Get-Native 'Call (CompileScript "FilthyCasual/Voice/ItemCount.txt") Stimpak') $stockCount 'Voice reads the real inventory'
Assert-Equal (Get-Native 'Call (CompileScript "FilthyCasual/Player/DrainSprintAP.txt") 3') 1 'Sprint AP cost executes'
Send-Game 'Call (CompileScript "FilthyCasual/Voice/LightOff.txt")' | Out-Null
Start-Sleep -Milliseconds 300
Assert-Equal (Get-Native 'TogglePipBoyLight') 0 'Voice turns the game light off'
Assert-Equal (Get-Native 'Call (CompileScript "FilthyCasual/Player/RestoreLight.txt")') 1 'Core restores the native light'
Start-Sleep -Milliseconds 300
Assert-Equal (Get-Native 'TogglePipBoyLight') 1 'The native light is back on'
