$ErrorActionPreference = 'Stop'
$r = 'D:\code\ttwvr-seated-controls'
$testName = if ($env:FC_WRIST_LAYOUT_QA -eq '1') {'workshop-wrist-qa.ps1'} else {'workshop-qa.ps1'}
$test = Join-Path $r ('tests\'+$testName)
$qa = Join-Path $r 'outputs\physical-workshop-qa.zip'
$stage = 'D:\TTWVR\MO2\mods\Filthy Casual Combined QA'
$library = 'NVSE\Plugins\FilthyCasualPhysicalWorkshop.dll'
$model = 'Meshes\FilthyCasual\EDEServiceGrippers.nif'
$orb = 'Meshes\FilthyCasual\HolsterPreviewOrb.nif'
$texture = 'Textures\FilthyCasual\HolsterPreviewOrb.dds'
$slots = @($qa, (Join-Path $stage $library), (Join-Path $stage $model),(Join-Path $stage $orb),(Join-Path $stage $texture))
if (@($slots | Where-Object { Test-Path -LiteralPath $_ }).Count) { throw 'Physical Workshop QA slot already exists' }
if (Get-Process FalloutNV -ErrorAction SilentlyContinue) { throw 'Game is already running' }
cmd.exe /d /c D:\code\ttwvr-seated-controls\build-physical-workshop.cmd
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$built = Join-Path $r 'build\physical-workshop'
python -B "$r\build-workshop-grippers.py" "$built\$model"
if ($LASTEXITCODE) { exit $LASTEXITCODE }
$rc=1
$state=Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'My Games\FalloutNV\TTWVR.state'
$stateBefore=[IO.File]::ReadAllBytes($state)
$combinedRunner=Join-Path $r 'tests\run-combined-qa.ps1'
$wristXml=Join-Path $r 'work\eyebot\mod\menus\prefabs\RobCoEyebot\wrist.xml'
$runnerBefore=$xmlBefore=$null
try {
    if ($env:FC_WRIST_LAYOUT_QA -eq '1') {
        $testStore=Join-Path $r 'sim-session\physical-holster-layouts.dat'
        Remove-Item -LiteralPath $testStore -ErrorAction SilentlyContinue
        $runnerBefore=[IO.File]::ReadAllBytes($combinedRunner)
        $xmlBefore=[IO.File]::ReadAllBytes($wristXml)
        $script=[IO.File]::ReadAllText($combinedRunner).Replace("'eyebot-outdoor-film.ps1'", "'eyebot-outdoor-film.ps1','workshop-wrist-qa.ps1'")
        [IO.File]::WriteAllText($combinedRunner,$script)
        Copy-Item -LiteralPath "$r\eyebot\wrist.xml" -Destination $wristXml -Force
    }
    & "$r\tools\ttr-holster-figure-eight.ps1" -StatePath $state -ShowMarkers:($env:FC_HOLSTERS_MOVE -eq '1' -or ($env:FC_HOLSTERS_ONLY -eq '1' -and $env:FC_HOLSTERS_HIDDEN -ne '1')) -Unplaced:($env:FC_HOLSTERS_MOVE -eq '1')
    Copy-Item -LiteralPath "$r\outputs\Filthy-Casual-All-Features-LOCAL-TEST.zip" -Destination $qa
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::Open($qa,'Update')
    try {
        $inputPath='NVSE/Plugins/SeatedControls/SeatedInput.dll'
        if ($entry=$zip.GetEntry($inputPath)) { $entry.Delete() }
        [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,"$r\build\SeatedInput.dll",$inputPath) | Out-Null
        [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,"$built\FilthyCasualPhysicalWorkshop.dll",$library.Replace('\','/')) | Out-Null
        [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,"$built\$model",$model.Replace('\','/')) | Out-Null
        [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,"$built\$orb",$orb.Replace('\','/')) | Out-Null
        [IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip,"$built\$texture",$texture.Replace('\','/')) | Out-Null
    } finally { $zip.Dispose() }
    powershell -NoProfile -File $combinedRunner -Test $testName -MaxSeconds 145 -NativeRender -UpstreamMod 'TTWVR 1.1.7 - Compatibility Test' -Archive 'physical-workshop-qa.zip'
    $rc=$LASTEXITCODE
} finally {
    [IO.File]::WriteAllBytes($state,$stateBefore)
    if ($runnerBefore) { [IO.File]::WriteAllBytes($combinedRunner,$runnerBefore) }
    if ($xmlBefore) { [IO.File]::WriteAllBytes($wristXml,$xmlBefore) }
    Remove-Item -LiteralPath $slots -ErrorAction SilentlyContinue
}
exit $rc
