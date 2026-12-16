. "$PSScriptRoot/runtime-helpers.ps1"
Send-XR @('spectator off','capture off','input clear','profile touch','head valid on','head pose 0 .95 0 0 -12 0')
Start-Sleep -Seconds 8
Send-Game 'load FC_Arcade_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','tdetect','tcai','coc GSProspectorSaloonInterior') | Out-Null
Start-Sleep -Seconds 4
Send-Game @('player.SetPosEx -325 -1070 3486','player.SetAngle Z 0','player.SetWeaponOut 0','Call ({ref dog} => dog.MoveTo player 0 105 0) (GetFormFromMod "FalloutNV.esm" "10588E")','Call ({ref dog} => dog.SetAngle Z 90) (GetFormFromMod "FalloutNV.esm" "10588E")','tai','sc_projected_on','TogglePipBoyLight 1','sc_lamp_shadowed') | Out-Null
Start-Sleep -Seconds 2
. "$PSScriptRoot/flashlight-aim.ps1"
$actor=@('X','Y','Z') | ForEach-Object {Get-Native ('Call ({ref dog} => dog.GetPos '+$_+') (GetFormFromMod "FalloutNV.esm" "10588E")')}
Write-Host "Cheyenne $actor"
# Inside the torso while the dog faces across the beam. The head is farther along +X.
$target=@(($actor[0]+11),$actor[1],($actor[2]+32))
$aim=Aim-Lamp $target
Write-Host "aim $($aim.error)"
function Depth {
    Start-Sleep -Milliseconds 700
    Send-Game 'sc_lamp_contact' | Out-Null
    (Get-Content "$script:Session/lamp-contact.json" -Raw | ConvertFrom-Json).shadowDistance
}
$body=Depth
$out=Join-Path $script:Repo 'evidence/flashlight-materials'
[IO.Directory]::CreateDirectory($out) | Out-Null
foreach ($stage in 'on','off','again') {
    if ($stage -eq 'off') { Send-Game 'sc_lamp_unshadowed' | Out-Null }
    else { Send-Game 'sc_lamp_shadowed' | Out-Null }
    Start-Sleep -Milliseconds 600
    & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Out "$out/cheyenne-$stage" -Quiet | Out-Null
}
& python -B "$PSScriptRoot/flashlight-material-delta.py" $out cheyenne $body
if($LASTEXITCODE){throw 'Restoring the shadow did not restore darkness in both eyes'}
Send-Game 'Call ({ref dog} => dog.Disable) (GetFormFromMod "FalloutNV.esm" "10588E")' | Out-Null
$empty=Depth
Write-Host "Depth with Cheyenne $body, without Cheyenne $empty"
if ($aim.error -gt 2.5 -or $body -le 0 -or $empty -lt $body+18) { throw 'No verified interception from Cheyenne at flank height' }
Write-Output "PASS Cheyenne torso blocks the beam; removing her reveals the room."