param([string[]]$Cases,[switch]$Quick,[string]$OutputDirectory,[switch]$Resume,[switch]$ListCases)
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
if(!$OutputDirectory){$OutputDirectory=Join-Path $repo ('evidence/regression-'+(Get-Date -Format 'yyyyMMdd-HHmmss'))}
$null=New-Item -ItemType Directory -Force $OutputDirectory
$OutputDirectory=(Resolve-Path -LiteralPath $OutputDirectory).Path
$manifest=Join-Path $OutputDirectory 'results.json'
if((Test-Path $manifest) -and !$Resume -and !$ListCases){throw 'Choose a fresh result directory or explicitly resume'}
$casesAll=@('filthy-full-native-category','filthy-native-category','screen-tree-full','screen-tree-wrist','settlement-free-building','settlement-free-founding','pool-tab-full','pool-tab-wrist','filthy-feature-gate-sweep','feature-setup-runtime')+
 @(Get-Content "$PSScriptRoot/full-feature-order.tmp.txt" | Where-Object {$_ -notin 'filthy-focus-motion','filthy-tabs-and-altitude','feature-setup-runtime'})+
 @('filthy-tabs-and-altitude','flashlight-reported-bridge.tmp','flashlight-native-upscaler.tmp','ttr117-road-runtime','controls-book-setdown-recheck.tmp')
$coverage=@(& "$PSScriptRoot/feature-regression-report.ps1" -OutputDirectory $OutputDirectory -ValidateOnly)
$casesAll+=@($coverage|Where-Object {$_ -notin $casesAll})
if($Quick -and !$Cases){$Cases=@('filthy-full-native-category','filthy-native-category','screen-tree-full','screen-tree-wrist','pool-tab-full','pool-tab-wrist','filthy-feature-gate-sweep','flashlight-native-upscaler.tmp','ttr117-road-runtime')}
if(!$Cases){$Cases=$casesAll}
if($ListCases){return $Cases}
$mutex=[Threading.Mutex]::new($false,'Local\FilthyCasualsReleaseRegression')
try {
 try{$locked=$mutex.WaitOne(0)}catch [Threading.AbandonedMutexException]{$locked=$true}
 if(!$locked){throw 'Another simulator regression is running'}

$results=@()
if($Resume -and (Test-Path $manifest)){$results=@(Get-Content $manifest -Raw|ConvertFrom-Json)}
$hash=(Get-FileHash -LiteralPath 'D:/TTWVR/MO2/mods/FC Private Native Category QA/NVSE/Plugins/FilthyCasualNativeSettings.dll').Hash
foreach($case in $Cases){
 if($case -notin $casesAll){throw "Unknown case $case"}
 # Explicit cases rerun even when they previously passed.
 if(Get-Process FalloutNV,mgsvtpp,MgsGroundZeroes -ErrorAction SilentlyContinue){throw 'Shared runtime is occupied'}
 $scriptName=if($case -like 'screen-tree-*' -or $case -like 'pool-tab-*'){'filthy-screen-tree'}else{$case}
 $log=Join-Path $OutputDirectory ($case+'.log')
 $pendingLog=$log+'.running'
 $started=Get-Date
 $env:FC_TEST_POOL=if($case -like 'pool-tab-*'){'1'}else{'0'}
 $env:FC_TEST_WRIST=if($case -like '*-wrist'){'1'}else{'0'}
 & pwsh -NoProfile -File "$PSScriptRoot/run-full-feature-qa.tmp.ps1" -Test "$PSScriptRoot/$scriptName.ps1" -MaxSeconds 330 -DesktopLaunch *> $pendingLog
 $exit=$LASTEXITCODE
 if(!(Test-Path -LiteralPath $pendingLog) -or !(Get-Item -LiteralPath $pendingLog).Length){throw "No output from $case. Previous completed log retained."}
 [IO.File]::Move($pendingLog,$log,$true)
 $asserts=@(Select-String -LiteralPath $log -SimpleMatch 'PASS:').Count
 $missing=@(Select-String -LiteralPath $log -Pattern '^UNAVAILABLE ' | ForEach-Object Line)
 $status=if($exit -ne 0){'FAIL'}elseif($missing.Count){'PARTIAL'}elseif(!$asserts){'NO ASSERTIONS'}else{'PASS'}
 $record=[ordered]@{test=$case;status=$status;assertions=$asserts;unavailable=$missing;exit=$exit;seconds=[int]((Get-Date)-$started).TotalSeconds;build=$hash;log=$log}
 $results=@($results|Where-Object test -ne $case)+[pscustomobject]$record
 [IO.File]::WriteAllText("$manifest.tmp",(ConvertTo-Json -InputObject $results -Depth 5))
 [IO.File]::Move("$manifest.tmp",$manifest,$true)
 & "$PSScriptRoot/feature-regression-report.ps1" -OutputDirectory $OutputDirectory
 Write-Output "$case $status ($asserts assertions)"
}
if(@($results|Where-Object status -ne 'PASS').Count){exit 1}

}finally{if($locked){$mutex.ReleaseMutex()};$mutex.Dispose()}
