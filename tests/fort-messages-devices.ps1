. "$PSScriptRoot/runtime-helpers.ps1"
$pageFile=Join-Path $script:Session 'wrist-settings-state.json'
function Page { Get-Content -Raw -LiteralPath $pageFile|ConvertFrom-Json }
function Button([int]$id) {
    Send-Game ('DispatchEvent "RobCo:EyebotWrist" (ar_Map "button"::{0})' -f $id)|Out-Null
    Start-Sleep -Milliseconds 200
}
function Select-Row([string]$label){
    $p=Page
    $row=[array]::IndexOf(@($p.labels),$label)
    if($row -lt 0){throw "Missing '$label' on $($p.title) [$($p.labels -join ', ')] $($p.note)"}
    if($p.onArm){
        for($i=0;$i -lt $p.count -and (Page).selected -ne $row;$i++){
            Send-XR 'click r press 165'; Start-Sleep -Milliseconds 330
        }
        Send-XR 'btn a press 170'; Start-Sleep -Milliseconds 420
    }else{
        for($i=0;$i -lt $p.count;$i++){
            $p=Page
            $first=[Math]::Max(0,[Math]::Min([int]$p.selected-2,[Math]::Max(0,$p.count-5)))
            if($row -ge $first -and $row -lt $first+5){Button (7120+$row-$first);return}
            if($row -lt $first){Button 7117}else{Button 7118}
        }
        throw "Could not scroll to $label"
    }
}
function Grip {
    Send-XR 'grip r 1';Start-Sleep -Milliseconds 190
    Send-XR 'grip r 0';Start-Sleep -Milliseconds 420
}
function ModalText {
    $dest=Join-Path $script:Session 'fort-qa-native-modal.txt'
    $expr='WriteStringToFile "'+$dest.Replace('\','/')+'" 0 "%z" (GetUIString "MessageMenu/NOGLOW_BRANCH/MM_MainRect/MM_MessageText/string")'
    if((Get-Native $expr) -eq 1 -and (Test-Path -LiteralPath $dest)){
        return (Get-Content -Raw -LiteralPath $dest)
    }
}
function Full-Notices {
    Send-Game 'TogglePipBoy 1002'|Out-Null;Start-Sleep -Milliseconds 850
    Button 7101;Button 7129
    Assert-Equal (Page).title 'ROBCO SETTLEMENTS' 'Full Pip-Boy opened the Build page'
    Select-Row 'Mod messages'
}
function Advance-Info {
    $p=Page
    $choices=@($p.labels|Where-Object {$_ -notin 'Message text','More choices'})
    if($choices.Count -ne 1 -or $choices[0] -notin 'Continue','OK','Close'){return $false}
    Write-Host ("Acknowledging earlier Forts information: "+$p.note)
    Select-Row $choices[0];return $true
}
Send-XR @('capture off','input clear','profile touch','head valid on','head pose 0 1.11 0 8 -29 0')
Send-Game 'load FC_RC18_Clean_Goodsprings'|Out-Null;Start-Sleep -Seconds 7
Send-Game 'player.SetWeaponOut 0'|Out-Null
$stable=0;$captured=$false
for($i=0;$i -lt 32 -and $stable -lt 6;$i++){
    $menu=Get-Native 'GetActiveMenuMode'
    if($menu -eq 1001){
        $body=ModalText;Write-Output "QA startup message: $body"
        if($body -match 'Wasteland Forts|Wasteland Defense|Fort Workbench|Water Tank is the centre|EC will now try|manual for Enclave Commander'){throw 'An opted-in mod raised a native startup box'}
        if(!$captured){Save-Eyes 'fort-messages-preexisting-startup'|Out-Host;$captured=$true}
        Send-Game 'MenuTapKey 28'|Out-Null;$stable=0
    }elseif($menu -eq 0){$stable++}else{$stable=0}
    Start-Sleep -Milliseconds 300
}
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Gameplay before issuing the native Forts tutorial'
# Replay the installed quest's exact ShowMessage call without resetting the player's fort progression.
Get-Native 'ShowMessage aaaSettlementSetup2'|Out-Null
Start-Sleep -Milliseconds 400
if((Get-Native 'GetActiveMenuMode') -eq 1001){Write-Output ("Native popup during tutorial: "+(ModalText));Save-Eyes 'fort-messages-tutorial-modal'|Out-Host}
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Tutorial allowed normal gameplay without a message box'
Send-XR @('head to 0 1.11 0 8 -29 0 560','hand l to grip -.07 .97 -.45 -12 47 152 650','hand r to grip -.045 .96 -.28 0 -15 0 650')
Start-Sleep -Milliseconds 950
Send-XR 'trigger r .99';Start-Sleep -Milliseconds 450
for($i=0;$i -lt 6;$i++){Grip;if((Page).onArm -and (Page).title -eq 'GENERAL SETTINGS'){break}}
Send-XR 'trigger r 0';Start-Sleep -Milliseconds 500
for($i=0;$i -lt 8 -and (Page).title -ne 'ROBCO SETTLEMENTS';$i++){Grip}
Select-Row 'Mod messages'
$enclaveWarning=$false;$enclaveSuccess=$false
for($i=0;$i -lt 12 -and (Page).note -notlike '*Water Tank*';$i++){
    if((Page).note -like '*EC will now try*'){$enclaveWarning=$true}
    if((Page).note -like '*NVSE check PASSED*'){$enclaveSuccess=$true}
    if(!(Advance-Info)){break}
}
Assert-Equal ((Page).note -like '*Water Tank*') $true 'Original Forts tutorial text appeared on the wrist'
Assert-Equal ($enclaveWarning -and $enclaveSuccess) $true 'Both original Enclave startup notices appeared in the device inbox'
Assert-Equal (Page).onArm 1 'Worn display owns the text'
Save-Eyes 'fort-messages-tutorial-wrist'|Out-Host
Select-Row 'Continue'
Park-Hands
# Only this new instance executes the native workbench script. Stage 2 polls GetButtonPressed.
$fixture='Call (CompileScript "FilthyCasual/QA/FortMessageWorkbench.txt") '
Send-Game 'player.AddItem SpareParts 3 1'|Out-Null
Get-Native ($fixture+'1')|Out-Null;Start-Sleep -Seconds 1
Get-Native ($fixture+'2')|Out-Null;Start-Sleep -Seconds 1
Assert-Equal (Get-Native ($fixture+'0')) 2 'Activated workbench is waiting for its native choice'
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Workbench request did not raise a HUD popup'
$carried=Get-Native 'player.GetItemCount SpareParts'
$stored=Get-Native 'aaaWFFortSuppliesRef.GetItemCount SpareParts'
$save='FC_QA_FortNotice_'+[DateTime]::UtcNow.ToString('yyyyMMddHHmmss')
Send-Game "save $save"|Out-Null;Start-Sleep -Seconds 2
Send-Game "load $save"|Out-Null;Start-Sleep -Seconds 7
Assert-Equal (Get-Native ($fixture+'0')) 2 'Pending workbench survived save and reload'
Full-Notices
for($i=0;$i -lt 12 -and (Page).labels -notcontains 'Store all Scrap Metal';$i++){
    if(!(Advance-Info)){break}
}
Assert-Equal ((Page).labels -contains 'Store all Scrap Metal') $true 'Saved original workbench choices appeared in the full Pip-Boy'
Assert-Equal ((Page).note -like '*Scrap Metal*') $true 'Workbench kept its formatted material counts'
Save-Eyes 'fort-messages-workbench-pipboy'|Out-Host
Select-Row 'Store all Scrap Metal'
Send-Game 'CloseAllMenus'|Out-Null;Start-Sleep -Seconds 1
Assert-Equal (Get-Native ($fixture+'0')) 0 'Original workbench script consumed its response'
Assert-Equal (Get-Native 'player.GetItemCount SpareParts') 0 'Workbench moved the carried scrap'
Assert-Equal (Get-Native 'aaaWFFortSuppliesRef.GetItemCount SpareParts') ($stored+$carried) 'Native fort storage received that exact quantity'
