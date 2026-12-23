. "$PSScriptRoot\runtime-helpers.ps1"
Send-XR @('capture off','pace free 60','input clear','head pose 0 1.1 0 0 -55 0','btn a press 180')
if(!$privateQA -or $env:FC_QA_INITIAL_SAVE -ne 'SC_QA_scope_autosave'){
    Send-Game @('load SC_QA_scope_autosave')|Out-Null
    Start-Sleep -Seconds 6
}
for($i=0;$i -lt 3 -and (Get-Addon).menu;$i++){Send-XR @('btn a press 180');Start-Sleep -Milliseconds 400}
Park-Hands
Send-Game @('player.SetWeaponOut 0','set GameHour to 12','player.SetPos X -72500','player.SetPos Y 2000','player.SetAngle Z 0')|Out-Null
Start-Sleep -Seconds 2
$fn='Call (CompileScript "FCBottleImpact.txt") '
function Start-BottleDrop([int]$Height,[string]$Offset,[string]$Label) {
    # PlaceAtMe can take several frames to acquire 3D. Give the body time
    # to load away from the target. Move it and start tracking on one tick.
    if($privateQA){
        $item=Get-Native ($fn+'"" 0 8 0 0 (-100)')
    }else{
        $item=Get-Native ($fn+'"" 0 '+$Height+' 0'+$Offset)
    }
    Assert-Equal ($item -ne 0) $true $Label | Out-Host
    $form='{0:X8}' -f [int32]$item
    if($privateQA){
        Start-Sleep -Milliseconds 700
        $script:dropLine=@(Get-Content -LiteralPath $script:GameLog).Count
        $move='expr '+$fn+'"'+$form+'" 4 '+$Height+' 0'+$Offset
        $reply=Send-Game @($move,"sc_track_bottle $form")
        if(!($reply -match "TEST EXPR.*ok=1 type=2 .*form=$form")){throw "Could not release $form at height $Height"}
    }else{
        Send-Game "sc_track_bottle $form"|Out-Null
    }
    return $form
}
function Assert-DropSamples([string]$Form,[int]$Height) {
    if(!$privateQA){return}
    $samples=@(Get-Content -LiteralPath $script:GameLog | Select-Object -Skip $script:dropLine |
        Where-Object {$_ -like "*BOTTLE SAMPLE ref=$Form valid=1 held=0 *"})
    Assert-Equal (@($samples -match 'contact=1 ').Count -gt 0) $true "Observed actual contact at height $Height for $Form"
    if($Height -eq 220){
        $falling=$false
        $landed=$false
        foreach($sample in $samples){
            if($sample -match 'contact=0 .*velocity=\S+ \S+ (-\S+) ' -and [double]$Matches[1] -lt -2.5){$falling=$true}
            if($falling -and $sample -match 'contact=1 '){$landed=$true;break}
        }
        Assert-Equal $landed $true "Observed unheld descent before contact for $Form"
    }
}
function Save-BottleView([string]$Label) {
    $pair=Save-Eyes $Label
    if($privateQA -and ($pair.Layers -lt 1 -or $pair.NonBlackPctL -le 0 -or $pair.NonBlackPctR -le 0)){
        throw "Missing composed eyes for $Label"
    }
    if($privateQA -and $env:FC_REVIEW_SHEETS -eq '1' -and $env:FC_QA_GLASS_CYCLE -ne '1'){
        $directory=Join-Path $script:Repo 'work/eye-review'
        [void][IO.Directory]::CreateDirectory($directory)
        & ffmpeg -loglevel error -y -i "$script:Session/check-eyes_sbs.png" -vf 'scale=2100:-2' -q:v 2 "$directory/$Label.jpg"
        if($LASTEXITCODE -ne 0){throw "Cannot review $Label"}
    }
    return $pair
}
$a=Get-Addon
if($privateQA){
    Assert-Equal (($a.featureMask -band (1 -shl 13)) -ne 0) $true 'Glass impacts enabled'
    foreach($record in '800','801','802'){
        Assert-Equal ((Get-Native ('GetFormFromMod "Filthy Casual Glass.esp" "'+$record+'"')) -ne 0) $true "Glass texture record $record loaded"
    }
}
$rx=$a.nativeGripPoints[1][0]-$a.nativeGripPoints[0][0];$ry=$a.nativeGripPoints[1][1]-$a.nativeGripPoints[0][1]
$len=[Math]::Sqrt($rx*$rx+$ry*$ry);$rx/=$len;$ry/=$len
$offset=(' ({0:F3}) ({1:F3})' -f (-$ry*100+$rx*20),($rx*100+$ry*20))
$before=$a.bottleBreaks
$id=Start-BottleDrop 8 $offset 'Native soft bottle fixture spawned'
Start-Sleep -Seconds 2
Assert-DropSamples $id 8
Assert-Equal (Get-Addon).bottleBreaks $before 'Gentle floor drop keeps bottle intact'
Assert-Equal (Get-Native ($fn+'"'+$id+'" 2 0 0 0 0')) 1 'Soft fixture removed natively'
Send-XR @('head pose 0 1.1 0 0 -55 0')
Save-BottleView 'bottle-ground-before'
if($privateQA){
    # Test the native effect dispatch. Do not record the desktop or claim
    # that an audio device or physical headset reproduced the sound.
    $firstLine=@(Get-Content -LiteralPath $script:GameLog).Count
}else{
    $audio=Start-Process -FilePath (Get-Command python).Source -ArgumentList @('-u',"$script:Repo\work\vehicle-controls\record-bottle-audio.py") -PassThru -WindowStyle Hidden
    $limit=[DateTime]::UtcNow.AddSeconds(8)
    while(!(Test-Path "$script:Repo\work\vehicle-controls\audio-ready.txt")){if([DateTime]::UtcNow -gt $limit){throw 'Audio capture did not start'};Start-Sleep -Milliseconds 50}
}
$id=Start-BottleDrop 220 $offset 'Native hard bottle fixture spawned'
Start-Sleep -Seconds 2
Assert-DropSamples $id 220
$a=Get-Addon
if(!$privateQA){$a|ConvertTo-Json -Depth 10|Set-Content "$script:Repo\work\vehicle-controls\bottle-impact-result.json"}
Send-Game @('sc_glass_state')|Out-Null
$glass=@(Get-Content "$script:Session\glass-state.json" -Raw|ConvertFrom-Json)[0]
$glass|ConvertTo-Json -Compress|Write-Output
$dx=$glass.tracking[0];$dy=$glass.tracking[1]-1.1;$dz=$glass.tracking[2]
$yaw=[Math]::Atan2(-$dx,-$dz)*180/[Math]::PI
$pitch=[Math]::Atan2($dy,[Math]::Sqrt($dx*$dx+$dz*$dz))*180/[Math]::PI
Send-XR @(("head pose 0 1.1 0 {0:F3} {1:F3} 0" -f $yaw,$pitch));Start-Sleep -Milliseconds 250
Save-BottleView 'bottle-impact-glass'
Assert-Equal $a.bottleBreaks ($before+1) 'Hard native collision shatters the bottle exactly once'
if($privateQA){
    $events=@(Get-Content -LiteralPath $script:GameLog | Select-Object -Skip $firstLine)
    Assert-Equal @($events -match 'BOTTLE DECAL accepted=1').Count 1 'One glass decal accepted'
    Assert-Equal @($events -match 'BOTTLE EFFECTS puff=1 sound=1').Count 1 'Particle and sound requested once'
}
# Manager list is a pending queue, not the active rendered decal count.
Start-Sleep -Seconds 11
Save-BottleView 'bottle-impact-after12s'
if($privateQA){Assert-Equal (Get-Addon).bottleBreaks ($before+1) 'Break does not repeat after settling'}
# Native pending queue count cannot establish the rendered lifetime.
if($privateQA -and $env:FC_QA_GLASS_CYCLE -eq '1'){
    # Repeat with independent bodies. Every cycle includes a gentle control
    # and a hard impact. Never infer a break solely from a disappeared object.
    for($round=2;$round -le 5;$round++){
        if($env:FC_QA_GLASS_CROWDED -ne '1'){
            $across=@(20,-38,78,20,20)[$round-1]
            $ahead=@(100,100,100,165,228)[$round-1]
            $offset=(' ({0:F3}) ({1:F3})' -f (-$ry*$ahead+$rx*$across),($rx*$ahead+$ry*$across))
        }
        foreach($height in 8,220){
            $id=Start-BottleDrop $height $offset "Cycle $round spawned at height $height"
            Start-Sleep -Seconds 2
            Assert-DropSamples $id $height
            if($height -eq 8){
                Assert-Equal (Get-Addon).bottleBreaks ($before+$round-1) "Cycle $round soft drop survives"
                Assert-Equal (Get-Native ($fn+'"'+$id+'" 2 0 0 0 0')) 1 "Cycle $round removed intact bottle"
            }else{
                Assert-Equal (Get-Addon).bottleBreaks ($before+$round) "Cycle $round one hard impact"
            }
        }
    }
    $events=@(Get-Content -LiteralPath $script:GameLog | Select-Object -Skip $firstLine)
    if($env:FC_QA_GLASS_CROWDED -eq '1'){
        Assert-Equal @($events -match 'BOTTLE DECAL accepted=[01]').Count 5 'One decal request per impact at the same spot'
    }else{
        Assert-Equal @($events -match 'BOTTLE DECAL accepted=1').Count 5 'Five accepted decals'
    }
    Assert-Equal @($events -match 'BOTTLE EFFECTS puff=1 sound=1').Count 5 'Five particle and sound requests'
}
