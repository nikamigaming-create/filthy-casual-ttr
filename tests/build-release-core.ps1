$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$stage=Join-Path $repo 'work/core-hotfix-source'
New-Item -ItemType Directory -Force $stage | Out-Null
Get-ChildItem -LiteralPath $repo -File | Where-Object {$_.Extension -in '.cpp','.hpp','.def' -or $_.Name -in 'build.cmd','msvc32.cmd'} | Copy-Item -Destination $stage -Force
foreach($dir in 'vehicle-vr','pool-vr','settlement-vr','enclave-vr','local-runtime','support'){
 $dest=Join-Path $stage $dir;New-Item -ItemType Directory -Force $dest | Out-Null
 Get-ChildItem -LiteralPath (Join-Path $repo $dir) -File | Where-Object {$_.Extension -in '.hpp','.cpp','.def'} | Copy-Item -Destination $dest -Force
}
New-Item -ItemType Directory -Force (Join-Path $stage 'third_party') | Out-Null
foreach($dir in 'openxr','miniz'){Copy-Item -LiteralPath (Join-Path $repo "third_party/$dir") -Destination (Join-Path $stage 'third_party') -Recurse -Force}
$baseline='5f834c0f78b6e79395869a0b262b8f0a06915c95'
$gate=git --work-tree=$repo --git-dir="$repo/.git" show "${baseline}:feature_setup.hpp"
if($LASTEXITCODE -ne 0){throw 'Release feature baseline unavailable'}
[IO.File]::WriteAllText((Join-Path $stage 'feature_setup.hpp'),($gate -join "`n")+"`n")
$p=Join-Path $stage 'plugin.cpp';$source=[IO.File]::ReadAllText($p)
$vehicle='if(auto module=GetModuleHandleW(L"FilthyCasualVehicles.dll"))if(GetProcAddress(module,"FC_FeatureGateVersion"))available|=fc_features::bit(fc_features::Driving)|fc_features::bit(fc_features::Flight)|fc_features::bit(fc_features::Riding);'
$pool='if(auto module=GetModuleHandleW(L"FilthyCasualPool.dll"))if(GetProcAddress(module,"FC_FeatureGateVersion"))available|=fc_features::bit(fc_features::Pool);'
if(-not $source.Contains($vehicle) -or -not $source.Contains($pool)){throw 'Pool WIP block changed; review before building a release'}
$source=$source.Replace($vehicle,'if(auto module=GetModuleHandleW(L"FilthyCasualVehicles.dll"))if(GetProcAddress(module,"FC_FeatureGateVersion"))available|=fc_features::addonMask;').Replace($pool,'')
[IO.File]::WriteAllText($p,$source)
$layer=Join-Path $stage 'input_layer.cpp'
$layerText=[IO.File]::ReadAllText($layer)
$include='#include "eyebot_wrist_overlay.hpp"'
$eyebot='eyebot_wrist_overlay::forward=dialogue_label::submit;height_layer::forwardEnd=eyebot_wrist_overlay::submit;'
if(!$layerText.Contains($include) -or !$layerText.Contains($eyebot)){throw 'Release Eyebot gate no longer matches its source'}
$layerText=$layerText.Replace($include,'').Replace('eyebot_wrist_overlay::cleanup();','').Replace($eyebot,'height_layer::forwardEnd=dialogue_label::submit;')
[IO.File]::WriteAllText($layer,$layerText)
Push-Location $stage
try { & cmd.exe /d /c build.cmd; if($LASTEXITCODE -ne 0){throw 'Isolated core build failed'} } finally {Pop-Location}
foreach($dll in 'SeatedControls.dll','SeatedInput.dll'){Copy-Item -LiteralPath (Join-Path $stage "build/$dll") -Destination (Join-Path $repo "build/$dll") -Force}
Write-Output 'Release core built with Pool unavailable; working source preserved.'
