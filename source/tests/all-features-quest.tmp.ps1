$ErrorActionPreference='Stop'
. "$PSScriptRoot/runtime-helpers.ps1"
$cases=Get-Content "$PSScriptRoot/full-feature-order.tmp.txt"
$folder='C:/Users/Developer/Documents/Codex/2026-11-07/ho/current-showcase/quest-driver-qa'
$results=@()
foreach($case in $cases) {
    $stopwatch=[Diagnostics.Stopwatch]::StartNew()
    $out=Join-Path $folder ($case+'.log')
    $failure=''
    try {
        Send-XR @('input clear','spectator off','video off')
        & "$PSScriptRoot/$case.ps1" *> $out
    } catch {
        $failure=$_.Exception.Message
    }
    $asserts=@(Select-String -LiteralPath $out -SimpleMatch 'PASS:' -ErrorAction SilentlyContinue).Count
    $result=if($failure){'FAILED'}elseif($asserts){'PASSED SCRIPT'}else{'UNVERIFIED'}
    $results+=[pscustomobject]@{test=$case;result=$result;assertions=$asserts;seconds=[int]$stopwatch.Elapsed.TotalSeconds;detail=$failure}
    $results|ConvertTo-Json|Set-Content (Join-Path $folder 'full-suite.json')
    Write-Output "$case | $result | $asserts assertions | $failure"
    $sessionState=Get-Content "$script:Session/state.json" -Raw|ConvertFrom-Json
    if(!(Get-Process -Id $sessionState.pid -ErrorAction SilentlyContinue)){throw 'The fixture game exited'}
}
