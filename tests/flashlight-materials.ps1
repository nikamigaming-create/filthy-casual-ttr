param([switch]$Temporal)
$ErrorActionPreference='Stop'
. "$PSScriptRoot/runtime-helpers.ps1"
Send-XR @('input clear','pace free 60','profile touch','head valid on')
Assert-Equal (Get-Native 'GetActiveMenuMode') 0 'In the game world before sampling materials'
function At([string]$xyz) {
    Send-Game @("player.SetPosEx $xyz",'player.SetAngle Z 0','set GameHour to 23') | Out-Null
    Start-Sleep -Seconds 2
}

. "$PSScriptRoot/flashlight-aim.ps1"
$out=Join-Path $script:Repo 'evidence/flashlight-materials'
[IO.Directory]::CreateDirectory($out) | Out-Null
function CheckSurface($name,$at,$target,$view){
 At $at
 Send-Game 'TogglePipBoyLight 1' | Out-Null
 Send-XR ("head to 0 .95 0 "+$view+" 0 450")
 Start-Sleep -Milliseconds 650
 $aim=Aim-Lamp $target
 if($aim.error -gt 3){throw "$name beam missed its target by $($aim.error) degrees"}
 Send-Game 'sc_lamp_shadowed' | Out-Null
 Start-Sleep -Milliseconds 650
 $state=Get-Addon
 Assert-Equal ([int]$state.lampShadow.active) 1 "$name shadow map"
 Assert-Equal ([int]$state.lampShadow.failures) 0 "$name shadow renderer"
 Assert-Equal $state.wristLight.temporalEyeCopy ([bool]$Temporal) "$name TTR temporal eye copy"
 Assert-Equal $state.visibleBeamSheets 0 "$name projected mode hides beam sheets"
 Send-Game 'sc_lamp_contact' | Out-Null
 $distance=(Get-Content "$script:Session/lamp-contact.json" -Raw | ConvertFrom-Json).shadowDistance
 if($distance -lt 30 -or $distance -gt 650){throw "$name measured unexpected first shadow depth $distance"}
 foreach($mode in 'on','off','again'){
  if($mode -eq 'off'){Send-Game 'sc_lamp_unshadowed'|Out-Null}else{Send-Game 'sc_lamp_shadowed'|Out-Null}
  Start-Sleep -Milliseconds 350
  & "$script:Repo/xrsim/xrsim-shot.ps1" -Dir $script:Session -Out "$out/$name-$mode" -Quiet | Out-Null
 }
 & python -B "$PSScriptRoot/flashlight-material-delta.py" $out $name $distance
 if($LASTEXITCODE){throw "$name shadow on/off/on comparison failed"}
 # Once the numeric results are durable, discard this test's duplicate image files.
 foreach ($stage in 'on','off','again') {
    $tag = "$name-$stage"
    foreach ($folder in $out,(Join-Path $script:Session 'capture')) {
        foreach ($suffix in '_left.png','_right.png','_sbs.png','-source_left.png','-source_right.png','-source_sbs.png') {
            $file = Join-Path $folder ($tag + $suffix)
            if ([IO.File]::Exists($file)) {
                    try { [IO.File]::Delete($file) }
                    catch [IO.IOException] { Write-Verbose "Capture writer still holds $file. Leaving the duplicate in place." }
                }
        }
    }
 }
}
Send-XR @('input clear','hand r to grip .38 .30 .10 0 0 0 400')
Send-Game @('tdetect','tcai','player.SetGhost 1','player.SetWeaponOut 0','sc_projected_on','coc GSProspectorSaloonInterior') | Out-Null
Start-Sleep -Seconds 5
CheckSurface 'bottles' '-120 -356 3480' @(-40,-250,3544) '-34 0'
CheckSurface 'glass' '-140 -270 3480' @(-60.7,-218.1,3540) '-55 0'
CheckSurface 'chair' '-361 -1114 3486' @(-376,-1026,3511) '9 -23'
Send-Game 'coc SLGoodspringsCaveINT' | Out-Null
Start-Sleep -Seconds 4
CheckSurface 'ceiling' '384 7056 384.1' @(390,7220,546) '0 22'
CheckSurface 'fungus' '85 7959 192' @(84,8072,230) '0 -19'
Send-Game 'cow WastelandNV 5 -22' | Out-Null
Start-Sleep -Seconds 4
CheckSurface 'grass' '22370 -88244 7518' @(22407.8,-88122.2,7546) '-17 -17'
Send-Game 'cow WastelandNV 7 -22' | Out-Null
Start-Sleep -Seconds 4
CheckSurface 'tree' '29207 -86749 7544' @(29236,-86596,7626) '-11 4'
Send-Game 'cow WastelandNV 6 -23' | Out-Null
Start-Sleep -Seconds 4
CheckSurface 'railing' '26665 -93710 7510' @(26476,-93346,7559) '17 -8'
CheckSurface 'sign' '27286 -87246 7640' @(27286,-87090,7761) '0 19'
Send-Game @('tdetect','tcai') | Out-Null