param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
$null=New-Item -ItemType Directory -Force $OutputDirectory
$OutputDirectory=(Resolve-Path $OutputDirectory).Path
$cases='check-reported-regressions','check-sprint','check-features','check-height-menu','check-controls','check-comfort','run-finger-unit','run-settings-unit','check-book','check-sticky-food','check-presentation','check-device-domains','build-arcade-drive','check-layer-startup','build-bottle-impact','build-glazing','build-ride-challenge','build-vehicle-frame','build-vehicle-road-fit'
Push-Location $repo
try{
 $domainCases='pool-cue','pool-chalkboard-test','pool-planner','pool-match-page','equipment-kits-test','equipment-wheels-test','fort-messages-test','lamp-falloff-unit','projected-pixel-gpu','robot-power-test','biped-model-test','vehicle-companion-creature-test','vehicle-bongo-test'
 # Cases own their build outputs, except this pair which shares menu-clicks-unit.
 $shared='check-height-menu','check-controls'
 $queue=New-Object Collections.Queue
 $queue.Enqueue($shared)
 foreach($case in $cases+$domainCases){if($case -notin $shared){$queue.Enqueue(@($case))}}
 $running=@();$done=@{}
 while($queue.Count -or $running.Count){
    while($queue.Count -and $running.Count -lt 8){
        $group=$queue.Dequeue()
        $steps=foreach($case in $group){
            $log=Join-Path $OutputDirectory "$case.log"
            $run=if($case -in $domainCases){"call `"$PSScriptRoot\run-domain-unit.cmd`" $case `"$OutputDirectory`""}else{"call `"$PSScriptRoot\$case.cmd`""}
            "$run > `"$log`" 2>&1","if errorlevel 1 (echo FAIL> `"$log.exit`") else (echo PASS> `"$log.exit`")"
        }
        $script=Join-Path $OutputDirectory "$($group[0]).group.cmd"
        Set-Content -LiteralPath $script -Encoding Ascii -Value (@('@echo off')+$steps)
        $process=Start-Process -FilePath $env:ComSpec -ArgumentList '/d','/c',"`"$script`"" -WorkingDirectory $repo -WindowStyle Hidden -PassThru
        $running+=[pscustomobject]@{process=$process;group=$group;script=$script}
    }
    Start-Sleep -Milliseconds 100
    foreach($item in @($running|Where-Object {$_.process.HasExited})){
        foreach($case in $item.group){
            $log=Join-Path $OutputDirectory "$case.log"
            # A missing marker means the group stopped early. Count it as a failure.
            $status=if(Test-Path -LiteralPath "$log.exit"){(Get-Content -LiteralPath "$log.exit" -TotalCount 1).Trim()}else{'FAIL'}
            Remove-Item -LiteralPath "$log.exit" -ErrorAction Ignore
            $done[$case]=[pscustomobject]@{test=$case;status=$status;exit=[int]($status -ne 'PASS');log=$log}
        }
        Remove-Item -LiteralPath $item.script
        $running=@($running|Where-Object {$_ -ne $item})
    }
 }
 $out=foreach($case in $cases+$domainCases){$done[$case]}
 $out|ConvertTo-Json|Set-Content (Join-Path $OutputDirectory 'unit-results.json')
 $out|Select-Object test,status
 if(@($out|Where-Object exit -ne 0).Count){exit 1}
}finally{Pop-Location}
