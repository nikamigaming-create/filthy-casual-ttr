param(
    [ValidateSet('fast','smoke','roster','bodies','armor','apparel','salvage','exposure','ages','combat','archery',
                 'presets','access','costume','pete','repair','checkpoint','fawkes-third','fawkes-vr','fawkes-bongos','fawkes-bongos-vr',
                 'fawkes-bongos-controls','buttercup','pocket-restart','mutant','ride-restart','vendor','companions','roads','restart','feature','reload-control')]
    [string]$Suite='fast',
    [ValidateRange(1,18)][int[]]$Looks,
    [switch]$WithWaste,
    [ValidateSet('center-cap','field-roundtrip','bottle-handoff','flashlight-reach','field-movement','wheel-pages','book-contacts')]
    [string]$Feature,
    [ValidateSet('1.3.1','1.3h4')][string]$Revision='1.3.1',
    [string]$Native=(Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games/FalloutNV')
)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$selection=@{FC_TTR_VERSION='1.3';FC_TTR_REVISION=$Revision;FC_QA_PRIVATE_VFS='1';FC_ARCHERY_KIT='0';FC_WASTE_CASE='smoke'}
$original=@{}
Push-Location $repo
try {
    foreach($key in $selection.Keys){
        $original[$key]=[Environment]::GetEnvironmentVariable($key,'Process')
        [Environment]::SetEnvironmentVariable($key,$selection[$key],'Process')
    }
    if($Suite -eq 'fast'){
        foreach($check in 'check-ttr13-abi','check-combined-slots','check-playable-races'){
            & python -B "$PSScriptRoot/$check.py"
            if($LASTEXITCODE){throw "Failed $check"}
        }
        $unit=Join-Path $repo 'work/race-regression/units'
        if(Test-Path -LiteralPath $unit){throw "Occupied test directory $unit"}
        $null=New-Item -ItemType Directory -Path $unit -Force
        try{
            & "$PSScriptRoot/run-feature-units.ps1" -OutputDirectory $unit
            if($LASTEXITCODE){throw 'Feature unit failure'}
        }finally{
            $dir=Get-Item -LiteralPath $unit
            if($dir.LinkType -or $dir.FullName -ne [IO.Path]::GetFullPath($unit) -or
               @(Get-ChildItem -LiteralPath $unit -Force | Where-Object {$_.LinkType -or $_.PSIsContainer}).Count){
                throw "Unexpected scratch contents in $unit"
            }
            Get-ChildItem -LiteralPath $unit -File -Force | ForEach-Object {Remove-Item -LiteralPath $_.FullName -Force}
            Remove-Item -LiteralPath $unit
        }
        return
    }
    if(!(Test-Path -LiteralPath $Native -PathType Container)){throw 'Supply the FalloutNV Documents directory using -Native'}
    $flags=@('--qa-only','--archery','--races','--combined-slot','--sync-test','--wrist-candidate',
             '--core-candidate','--pool-candidate','--candidate','--loose-book','--wheel-markers','--reduced','--raster','--sound','--no-dlss')
    if(($Suite -like 'fawkes-*' -or $Suite -in 'buttercup','pocket-restart','mutant','ride-restart','vendor','companions') -and ($Looks -or $WithWaste)){
        throw 'Use a fresh Core Plus session with the stock adult rider for rides'
    }
    if($WithWaste -or $Suite -eq 'roads'){$flags+='--the-long-haul'}
    if($Suite -eq 'reload-control'){
        if($Looks -or $WithWaste){throw 'The reload control uses the Core Plus human without the race plugin.'}
        $flags+=@('--races-control','--reload-control','--pause-quit')
    }elseif($Suite -eq 'feature'){
        if(!$Feature -or $Looks.Count -ne 1){throw 'Specify -Feature and one -Looks number'}
        $flags+=@('--race-case',"$($Looks[0])",'--private-cases',$Feature)
    }elseif($Suite -in 'pocket-restart','ride-restart'){
        $flags+=@('--save-restart','--pause-quit',"--$($Suite.ToLowerInvariant())")
    }elseif($Suite -eq 'restart'){
        $restarts=@{3='';4='glowing';5='mutant-kit';17='vault';18='scout'}
        if($Looks.Count -ne 1 -or !$restarts.ContainsKey($Looks[0])){throw 'Choose one of 3, 4, 5, 17, 18 for a restart'}
        $flags+=@('--save-restart','--pause-quit')
        if($Looks[0] -ne 3){$flags+="--$($restarts[$Looks[0]])-restart"}
    }else{
        $flags+=@('--race-suite',$Suite.ToLowerInvariant(),'--pause-quit')
        if($Looks){
            if($Suite -in 'roster','salvage','roads','checkpoint'){throw 'This suite selects its own cases'}
            $flags+=@('--race-looks',($Looks -join ','))
        }
    }
    & python -B -u "$PSScriptRoot/private-playtest.py" $Native @flags
    if($LASTEXITCODE){throw 'Private session failed. See the last scenario and exit reports above.'}
}finally{
    foreach($key in $original.Keys){[Environment]::SetEnvironmentVariable($key,$original[$key],'Process')}
    Pop-Location
}
