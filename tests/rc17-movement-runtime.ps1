. "$PSScriptRoot\runtime-helpers.ps1"

Send-XR @('capture off','pace free 60','input clear','head valid on','head pose 0 1.10 0 0 -8 0','btn a press 180')
Send-Game 'load FC_RC16_Base_And_Squad'|Out-Null
Start-Sleep -Seconds 6
for($i=0;$i -lt 6 -and (Get-Addon).nativeTopMenu -eq 1001;++$i){Send-XR 'btn a press 145';Start-Sleep -Milliseconds 400}
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Movement check starts in live gameplay'
Park-Hands
Send-Game @('player.SetGhost 1','player.SetAV CarryWeight 5000','player.RestoreAV ActionPoints 500', 'player.SetPos X -54000','player.SetPos Y -79550')|Out-Null

function Measure-Pace([string]$Label,[string]$Stick,[bool]$Sprint){
    Send-XR 'stick l 0 0'
    Start-Sleep -Milliseconds 530
    Send-Game @('player.SetPos X -54000','player.SetPos Y -79550')|Out-Null
    Start-Sleep -Milliseconds 650
    $x=Get-Native 'player.GetPos X';$y=Get-Native 'player.GetPos Y'
    $ap=(Get-Addon).sprint.ap
    Send-XR "stick l 0 $Stick"
    Start-Sleep -Milliseconds 680
    $during=(Get-Addon).sprint
    Assert-Equal $during.active $Sprint "$Label sprint status"|Out-Host
    if($Sprint){ Assert-Equal ($during.ap -lt $ap) $true 'Sprinting drains AP'|Out-Host }
    Send-XR 'stick l 0 0'
    $dx=(Get-Native 'player.GetPos X')-$x;$dy=(Get-Native 'player.GetPos Y')-$y
    $distance=[Math]::Sqrt($dx*$dx+$dy*$dy)
    Write-Host "$Label at $Stick stick traveled $distance game units"
    return $distance
}

Assert-Equal ([bool](Get-Addon).sprint.installed) $true 'Native sprint speed adapter installed'
$idle=Measure-Pace 'Dead zone' '.12' $false
$walk=Measure-Pace 'Walking' '.42' $false
$run=Measure-Pace 'Running' '.77' $false
$sprint=Measure-Pace 'Sprinting' '1' $true
Assert-Equal ($idle -lt 2 -and $walk -gt 10) $true 'Distinct neutral and walking ranges'
Assert-Equal ($run -gt 1.30*$walk) $true 'Running travels farther than walking'
Assert-Equal ($sprint -gt 1.35*$run) $true 'Sprinting travels farther than running'

function Tap([string]$b){Send-XR "btn $b press 150";Start-Sleep -Milliseconds 280}
function Down {Send-XR 'stick r 0 -1';Start-Sleep -Milliseconds 190;Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 320}
function Right {Send-XR 'stick r 1 0';Start-Sleep -Milliseconds 155;Send-XR 'stick r 0 0';Start-Sleep -Milliseconds 290}
Send-Game 'sc_settings'|Out-Null
Start-Sleep -Milliseconds 350
1..5|ForEach-Object {Down}
Tap a
Down
Tap a
Assert-Equal (Get-Addon).settingsPage 8 'Movement zones opens under Hands and walking'
Down
$settings=$env:FC_TEST_CONFIG
if(!$settings){$settings='D:\TTWVR\MO2\profiles\TTWVR - RC16 Full Test\RC16-Play.ini'}
Right
Assert-Equal ([bool](Select-String -LiteralPath $settings -Pattern '^Deadzone=0\.160$' -Quiet)) $true 'In-game walk threshold saves independently'
Down
Right
Assert-Equal ([bool](Select-String -LiteralPath $settings -Pattern '^RunStart=0\.610$' -Quiet)) $true 'In-game run threshold saves independently'
Down
Right
Assert-Equal ([bool](Select-String -LiteralPath $settings -Pattern '^StartThreshold=0\.98$' -Quiet)) $true 'In-game sprint threshold saves independently'
Tap b
Tap b
Tap b
