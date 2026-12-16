param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$null=New-Item -ItemType Directory -Force $OutputDirectory
$OutputDirectory=(Resolve-Path $OutputDirectory).Path
$cases='check-reported-regressions','check-sprint','check-features','check-height-menu','check-controls','check-comfort','run-finger-unit','run-settings-unit','check-book','check-sticky-food','check-presentation','check-device-domains','build-arcade-drive','check-layer-startup','build-bottle-impact','build-glazing','build-ride-challenge','build-vehicle-frame','build-vehicle-road-fit'
Push-Location $repo
try{
 $out=foreach($case in $cases){
    $log=Join-Path $OutputDirectory "$case.log"
    & "$PSScriptRoot/$case.cmd" *> $log
    [pscustomobject]@{test=$case;status=if($LASTEXITCODE){'FAIL'}else{'PASS'};exit=$LASTEXITCODE;log=$log}
 }
 $domainCases='pool-cue','pool-chalkboard-test','pool-planner','pool-match-page','equipment-kits-test','equipment-wheels-test','fort-messages-test','lamp-falloff-unit','projected-pixel-gpu'
 foreach($case in $domainCases){
    $log=Join-Path $OutputDirectory "$case.log"
    & "$PSScriptRoot/run-domain-unit.cmd" $case $OutputDirectory *> $log
    $out+= [pscustomobject]@{test=$case;status=if($LASTEXITCODE){'FAIL'}else{'PASS'};exit=$LASTEXITCODE;log=$log}
 }
 $out|ConvertTo-Json|Set-Content (Join-Path $OutputDirectory 'unit-results.json')
 $out|Select-Object test,status
 if(@($out|Where-Object exit -ne 0).Count){exit 1}
}finally{Pop-Location}
