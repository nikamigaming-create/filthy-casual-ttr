param([Parameter(Mandatory)][string]$OutputDirectory,[switch]$ValidateOnly)
$ErrorActionPreference='Stop'
$catalog=Import-PowerShellDataFile "$PSScriptRoot/feature-regressions.psd1"
$definitions=[regex]::Matches([IO.File]::ReadAllText("$PSScriptRoot/../feature_setup.hpp"),'(?m)^ \{"([^"]+)","([^"]+)"')
$keys=@($definitions|ForEach-Object {$_.Groups[1].Value})
if(!$keys.Count -or (Compare-Object $keys @($catalog.Keys))){throw 'Feature test catalog differs from the registered feature switches'}
$areas=[ordered]@{}
foreach($definition in $definitions){$areas[$definition.Groups[2].Value]=@($catalog[$definition.Groups[1].Value])}
$areas['FILTHY navigation and submenus']=@('filthy-full-native-category','filthy-native-category','screen-tree-full','screen-tree-wrist','pool-tab-full','pool-tab-wrist')
$areas['Feature switches off / on / restore']=@('filthy-feature-gate-sweep','feature-setup-runtime')
$areas['Equipment profiles and kits']=@('equipment-devices')
$areas['ED-E, repair station and ingredient crafting']=@('workshop-qa')
$areas['Eyebot capture, export and flight']=@('eyebot-native-capture','filthy-tabs-and-altitude')
$areas['Voice page and recognized commands']=@('film-voice-from-save','robco-voice-qa')
$cases=@($areas.Values|ForEach-Object {$_}|Sort-Object -Unique)
foreach($case in $cases){
    $scriptName=if($case -like 'screen-tree-*' -or $case -like 'pool-tab-*'){'filthy-screen-tree'}else{$case}
    if(!(Test-Path -LiteralPath "$PSScriptRoot/$scriptName.ps1")){throw "Missing test file for $case"}
}
if($ValidateOnly){return $cases}
$records=@{}
if(Test-Path "$OutputDirectory/results.json"){foreach($r in @(Get-Content "$OutputDirectory/results.json" -Raw|ConvertFrom-Json)){$records[$r.test]=$r}}
$lines=@('# Filthy Casuals simulator regression','',('Updated '+(Get-Date -Format 'yyyy-MM-dd HH:mm:ss K')),'')
$counts=@($records.Values|Group-Object status|Sort-Object Name|ForEach-Object {"$($_.Count) $($_.Name)"})
$checks=($records.Values|Measure-Object assertions -Sum).Sum
$lines+="Simulator cases completed: $($records.Count). $($counts -join ', '). Passed assertions: $checks."
if(Test-Path "$OutputDirectory/units/unit-results.json"){
 $units=@(Get-Content "$OutputDirectory/units/unit-results.json" -Raw|ConvertFrom-Json)
 $passed=@($units|Where-Object status -eq 'PASS').Count
 $lines+="Compiled checks: $passed of $($units.Count) passed. [Unit results](units/unit-results.json)"
}
$lines+=@('','| Feature | Simulator result | Cases |','|---|---|---|')
foreach($name in $areas.Keys){
    $states=@(foreach($case in $areas[$name]){if($records.ContainsKey($case)){$records[$case].status}else{'PENDING'}})
    $state=if('FAIL' -in $states){'FAIL'}elseif('NO ASSERTIONS' -in $states){'NO ASSERTIONS'}elseif('PENDING' -in $states){'PENDING'}elseif('PARTIAL' -in $states){'PARTIAL'}else{'PASS'}
    $links=foreach($case in $areas[$name]){if($records.ContainsKey($case)){"[$case]($case.log)"}else{$case}}
    $lines+="| $name | $state | $($links -join ', ') |"
}
$lines+=@('','Partial means the case recorded unavailable coverage. The Goodsprings screen checks record Pool as unavailable there. Separate Pool cases exercise it in the saloon.','', 'The two-player Pool case uses one headset in hotseat mode. Live network play, physical Index pressure and the Quest optics need separate hardware checks.')
$lines+=@('','## Open results','','| Case | Finding |','|---|---|')
foreach($case in $records.Keys|Sort-Object){
 $r=$records[$case]
 if($r.status -eq 'PASS'){continue}
 $plain=((Get-Content $r.log -Raw -ErrorAction SilentlyContinue) -replace '\x1b\[[0-9;]*[A-Za-z]','')
 $messages=@($plain -split '\r?\n'|Where-Object {$_ -match '^\s*\|\s+.+\S' -and $_ -notmatch '\|\s+[~^]+\s*$'}|ForEach-Object {$_.Trim().TrimStart('|').Trim()})
 $finding=if($r.unavailable){$r.unavailable -join ', '}elseif($messages.Count){$messages -join ' '}elseif($r.status -eq 'NO ASSERTIONS'){'Completed without an assertion.'}else{'See the case log.'}
 $lines+="| [$case]($case.log) | $($finding.Replace('|','/')) |"
}
if(Test-Path "$OutputDirectory/arcade-rim-geometry.log"){
 $lines+=@('','## Steering wheels','','[Imported steering rim measurements](arcade-rim-geometry.log). These measurements cover the seven imported wheel meshes through a 180-degree sweep. The truck session used stock vehicle handling. The separate Roadster case runs with arcade handling enabled.')
}
[IO.File]::WriteAllLines("$OutputDirectory/report.md.tmp",[string[]]$lines)
[IO.File]::Move("$OutputDirectory/report.md.tmp","$OutputDirectory/report.md",$true)
