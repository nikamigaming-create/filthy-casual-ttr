. "$PSScriptRoot/runtime-helpers.ps1"
Send-XR @('spectator off','capture off','input clear','profile touch','head valid on','head pose 0 1.11 0 0 -15 0')
Start-Sleep -Seconds 8
Send-Game 'load FC_Arcade_Goodsprings' | Out-Null
Start-Sleep -Seconds 7
Send-Game @('CloseAllMenus','player.SetWeaponOut 0','set GameHour to 23','TogglePipBoyLight 0') | Out-Null
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'Goodsprings save entered gameplay'
$root=Join-Path $script:Repo 'evidence/goodsprings-wrist'
if ((Get-Addon).wristLight.temporalEyeCopy){ $root += '-temporal' }
New-Item -ItemType Directory -Path $root -Force | Out-Null
function Capture([string]$label){
    & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Out "$root/$label" -Quiet | Out-Null
}
$flag=Join-Path $script:Session 'light-camera.enable'
$hadFlag=Test-Path -LiteralPath $flag
$start=[datetime]::UtcNow
try {
    if(!$hadFlag){[IO.File]::WriteAllText($flag,'')}
    foreach($pose in @(@('forward','-.22 .95 -.46 0 50 0'),@('ground','-.16 1.02 -.30 -15 18 0'),@('near-ground','-.24 .91 -.44 25 -12 0'),@('raised','-.12 1.08 -.21 -26 46 0'))){
        Send-XR "hand l to grip $($pose[1]) 0"
        Start-Sleep -Milliseconds 800
        Capture "$($pose[0])-off"
        Send-Game 'TogglePipBoyLight 1' | Out-Null
        Start-Sleep -Milliseconds 900
        $addon=Get-Addon
        $lamp=$addon.wristLight
        Send-Game 'sc_lamp_contact' | Out-Null
        $depth=(Get-Content "$script:Session/lamp-contact.json" -Raw | ConvertFrom-Json).shadowDistance
        $terrain=Get-Native "GetTerrainHeight $($lamp.target[0]) $($lamp.target[1])"
        Write-Output "Shadow-map first contact $depth game units. Terrain Z at collision hit $terrain"
        $sample=[ordered]@{shadowDistance=$depth;terrainZ=$terrain;lamp=$lamp;lens=$addon.lampLens;sheets=$addon.visibleBeamSheets;wrist=$addon.palms[0]}
        $sample | ConvertTo-Json -Depth 5 | Set-Content "$root/$($pose[0]).json"
        Write-Output ("{0} wrist=({1}) lamp=({2}) hit={3} target=({4}) lens=({5}) draws={6} temporal={7}" -f $pose[0],($sample.wrist -join ','),($lamp.origin -join ','),$lamp.hit,($lamp.target -join ','),($sample.lens -join ','),$lamp.projectedDraws,$lamp.temporalEyeCopy)
        Assert-Equal $sample.sheets 0 'Projected mode hides every crossed sheet'
        Capture "$($pose[0])-on"
        if($pose[0] -eq 'ground'){
            Send-Game 'sc_lamp_unshadowed' | Out-Null
            Start-Sleep -Milliseconds 550
            Capture 'ground-unshadowed'
            Send-Game 'sc_lamp_shadowed' | Out-Null
        }
        Assert-Equal $lamp.nativeOn $true 'Native light is on'
        Assert-Equal (@($sample.lens).Count) 3 'Physical lamp has a lens'
        $errorSquared=0.;$reachSquared=0.
        for($i=0;$i -lt 3;$i++){
            $errorSquared += [math]::Pow($sample.lens[$i]-$lamp.origin[$i],2)
            $reachSquared += [math]::Pow($lamp.origin[$i]-$lamp.target[$i],2)
        }
        Write-Output ('Measured range {0:N2} m, lens to emitter {1:N3} m' -f ([math]::Sqrt($reachSquared)/69.99125),([math]::Sqrt($errorSquared)/69.99125))
        Assert-Equal ($errorSquared -lt 1.) $true 'Lamp lens agrees with the ray origin within one game unit'
        Assert-Equal ($lamp.projectedDraws -gt 0 -and $lamp.projectedFailures -eq 0) $true 'World projector rendered'
        Send-Game 'TogglePipBoyLight 0' | Out-Null
        Start-Sleep -Milliseconds 450
    }
    $camera=Get-Item -LiteralPath (Join-Path $script:Session 'light-camera.txt')
    if($camera.LastWriteTimeUtc -lt $start){throw 'No fresh world camera samples for these eye frames'}
    & python -B "$PSScriptRoot/goodsprings-project-hit.py" $root $camera.FullName
    if($LASTEXITCODE){throw 'Final eye does not show the projected contact'}
} finally {
    if(!$hadFlag -and (Test-Path -LiteralPath $flag)){Remove-Item -LiteralPath $flag}
}