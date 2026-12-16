# Local x86 checks only. Launch the private simulator separately for gameplay.
$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$false
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    foreach ($folder in 'build','build/vehicle-vr','build/showcase','work') {
        New-Item -ItemType Directory -Force $folder | Out-Null
    }
    $cases=@(Get-ChildItem tests/check-*.cmd,tests/run-finger-unit.cmd,tests/run-settings-unit.cmd |
        ForEach-Object BaseName)
    $cases+=@('build-arcade-drive','build-ride-challenge','build-vehicle-frame','build-vehicle-road-fit')
    $domains=@('wrist-unit','base-manifest-unit','cabin-seat-test','equipment-kits-test')
    $results=foreach ($test in ($cases+$domains)) {
        if ($test -in $domains) { $output=& .\tests\run-domain-unit.cmd $test build 2>&1 }
        else { $output=& ".\tests\$test.cmd" 2>&1 }
        $code=$LASTEXITCODE
        if ($code) { Write-Warning ($output -join "`n") }
        [pscustomobject]@{Test=$test;ExitCode=$code}
    }
    $results | Format-Table -AutoSize
    $failed=@($results|Where-Object ExitCode -ne 0)
    if ($failed.Count) { throw "$($failed.Count) of $($results.Count) local checks failed" }
    Write-Output "Passed $($results.Count) local checks"
} finally {
    Pop-Location
}
