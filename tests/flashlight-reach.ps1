. "$PSScriptRoot/runtime-helpers.ps1"
$script:missingDepth=@()
$script:rangeSamples=@()
function Get-LightEvidenceDirectory($light) {
    if ($privateQA) {return $script:Session}
    $renderer=if ($light.temporalEyeCopy) { 'temporal' } else { 'native' }
    $dir=Join-Path "$script:Repo/evidence" "flashlight-reach-$renderer"
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
    return $dir
}
function Capture-Light([string]$name) {
    Start-Sleep -Milliseconds 700
    $light=(Get-Addon).wristLight
    $wanted=$name -notin 'dark','off'
    for($i=0;$i -lt 8 -and $light.nativeOn -ne $wanted;$i++){
        Start-Sleep -Milliseconds 200
        $light=(Get-Addon).wristLight
    }
    $path=Join-Path (Get-LightEvidenceDirectory $light) "flashlight-reach-$name"
    & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Out $path -Quiet | Out-Null
    $light | ConvertTo-Json | Set-Content "$path-state.json"
    Assert-Equal $light.nativeOn $wanted "$name native flashlight state"
    if ($light.nativeOn) {
        Assert-Equal ($light.projectedDraws -gt 0 -and $light.projectedFailures -eq 0) $true "$name projector"
        Assert-Equal $light.fillActive 0 "$name no point lights"
        if($privateQA){
            # The 1.2 raster path uses the projector depth buffer for first contact.
            $file=Join-Path $script:Session 'lamp-contact.json'
            if(Test-Path -LiteralPath $file){Remove-Item -LiteralPath $file}
            Send-Game 'sc_lamp_contact'|Out-Null
            $sample=Get-Content -LiteralPath $file -Raw|ConvertFrom-Json
            $ray=0
            for($i=0;$i -lt 3;$i++){ $ray += [Math]::Pow($light.target[$i]-$light.origin[$i],2) }
            $sample | Add-Member -NotePropertyName nativeHit -NotePropertyValue $light.hit
            if($light.hit){$sample | Add-Member -NotePropertyName rayEnd -NotePropertyValue ([Math]::Round([Math]::Sqrt($ray),2))}
            Write-Output "Shadow $name $($sample|ConvertTo-Json -Compress)"
            Assert-Equal $sample.readback 1 "$name shadow map readable"
            $depth=$sample.shadowDistance
            if($env:FC_QA_LAMP_LIMIT){
                $script:rangeSamples+=$name
                # Fixed cave poses. Check the independent collision ray and the
                # exact centre texel on both sides of the configured far plane.
                $limit=[int]$env:FC_QA_LAMP_LIMIT
                $bounds=@{'far'=@(15.5,17.5);'far-rock'=@(36,41);'near-eye'=@(5.5,7);'head-turn'=@(5.5,7)}
                $contact=$sample.collisionDistance/69.99125
                $interval=$bounds[$name]
                Assert-Equal ([math]::Abs($sample.farPlane/69.99125-$limit) -lt .01) $true "$name configured range"
                Assert-Equal ($interval.Count -eq 2 -and $contact -gt $interval[0] -and $contact -lt $interval[1]) $true "$name fixture collision distance"
                if($contact -gt $limit){
                    Assert-Equal $depth 0 "$name centre beyond the configured range stays clear"
                }else{
                    Assert-Equal ($depth -gt 0 -and $depth -lt $sample.farPlane -and [math]::Abs($depth/69.99125-$contact) -lt 1.5) $true "$name rendered contact agrees with the cave surface"
                }
            }elseif(!($depth -gt 0)){$script:missingDepth+=$name}
            Assert-Equal ((Get-Addon).wristLight.projectedDraws -gt $light.projectedDraws) $true "$name projector still drawing"
            return
        }
        Assert-Equal $light.hit $true "$name wrist ray reaches geometry"
        $distance=0
        for($i=0;$i -lt 3;$i++){ $distance += [Math]::Pow($light.target[$i]-$light.origin[$i],2) }
        Write-Output "$name wrist to hit: $([Math]::Round([Math]::Sqrt($distance)/69.99125,1)) m, temporal eye copy: $($light.temporalEyeCopy)"
    }
}
Send-XR @('spectator off','capture off','input clear','profile touch','head valid on','head pose 0 1.11 0 0 -8 0')
if(!$privateQA -or $env:FC_QA_INITIAL_SAVE -ne 'FC_RC18_Clean_Goodsprings'){
    Send-Game 'load FC_RC18_Clean_Goodsprings' | Out-Null
    Start-Sleep -Seconds 7
}
for ($i=0;$i -lt 10 -and (Get-Native 'GetActiveMenuMode') -eq 1001;$i++) {
    Send-Game 'MenuTapKey 28' | Out-Null
    Start-Sleep -Milliseconds 500
}
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Fixture entered gameplay'
Send-Game 'coc SLGoodspringsCaveINT' | Out-Null
Start-Sleep -Seconds 6
Send-Game @('player.SetPosEx 384 7056 384.1','player.SetAngle Z 0','player.SetWeaponOut 0','TogglePipBoyLight 0') | Out-Null
$wall=$privateQA -and $env:FC_QA_LAMP_WALL -eq '1'
$rock=$privateQA -and $env:FC_QA_LAMP_ROCK -eq '1'
if($rock){Send-XR 'hand l to grip -.22 .95 -.46 -27 48 0 600'}
elseif($wall){Send-XR 'hand l to grip -.22 .95 -.46 -10 50 0 600'}
else{Send-XR 'hand l to grip -.22 .95 -.46 0 50 0 600'}
Capture-Light 'dark'
Send-Game 'TogglePipBoyLight 1' | Out-Null
Capture-Light 'far'
if($privateQA){
    # Keep the original edge-of-cave pose and its strict center check.
    # Sample a second direction into the rock alongside the open tunnel.
    if($rock){Send-XR 'hand l to grip -.22 .95 -.46 -31 46 0 600'}
    elseif($wall){Send-XR 'hand l to grip -.22 .95 -.46 -17 47 0 600'}
    else{Send-XR 'hand l to grip -.22 .95 -.46 6 47 0 600'}
    Capture-Light 'far-rock'
    if($wall){
        foreach($angle in -22,-27){
            Send-XR "hand l to grip -.22 .95 -.46 $angle 48 0 600"
            Capture-Light "wall$angle"
        }
    }
}
Send-XR 'hand l to grip -.12 1.08 -.21 -26 46 0 650'
Capture-Light 'near-eye'
Send-XR 'head to .08 1.11 .04 18 -8 0 650'
Capture-Light 'head-turn'
Send-Game 'TogglePipBoyLight 0' | Out-Null
Capture-Light 'off'
& python -B "$PSScriptRoot/flashlight-eye-deltas.py" (Get-LightEvidenceDirectory (Get-Addon).wristLight)
if ($LASTEXITCODE) { throw 'The final-eye images failed the lighting or motion check' }
if($privateQA -and $env:FC_QA_LAMP_LIMIT){
    Assert-Equal ($script:rangeSamples -join ',') 'far,far-rock,near-eye,head-turn' 'All four range samples measured'
}elseif($privateQA){Assert-Equal ($script:missingDepth -join ',') '' 'Missing wrist shadow contacts'}
