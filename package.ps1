param([ValidatePattern('^[A-Za-z0-9._-]+\.zip$')][string]$OutputName = 'Filthy-Casual-TTR-1.8.0-beta.4-rc.20.zip', [string]$ReleaseCommit='', [switch]$Development, [switch]$NativeSettings, [string]$CoreArchive='', [ValidatePattern('^[A-Za-z0-9._-]+\.zip$')][string]$RepackFrom, [ValidatePattern('^\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?$')][string]$Version='1.8.0-beta.4-rc.20')
$ErrorActionPreference = 'Stop'
$repo = $PSScriptRoot
$out = Join-Path $repo 'outputs'
if (!$PSBoundParameters.ContainsKey('NativeSettings') -and !$CoreArchive -and $Version -eq '1.8.0-beta.4-rc.20') {
    $NativeSettings = $true
}

# Direct allowlisted ZIP creation: no reused staging tree or enclosing mod folder.
# Destination paths are relative to MO2's data root and use ZIP-standard slashes.
$files = [ordered]@{
    'NVSE/Plugins/SeatedControls.dll' = 'build/SeatedControls.dll'
    'NVSE/Plugins/SeatedControls.ini' = 'SeatedControls.ini'
    'NVSE/Plugins/SeatedControls/SeatedInput.dll' = 'build/SeatedInput.dll'
    'NVSE/Plugins/SeatedControls/SeatedInput.json' = 'SeatedInput.json'
    'Filthy Casual Reload Parts.esp' = 'build/reload-parts/mod/Filthy Casual Reload Parts.esp'
    'meshes/FilthyCasual/reload-carrier.nif' = 'build/reload-parts/mod/meshes/FilthyCasual/reload-carrier.nif'
    'textures/FilthyCasual/reload-carrier.dds' = 'build/reload-parts/mod/textures/FilthyCasual/reload-carrier.dds'
    'Filthy Casual Glass.esp' = 'build/glass-assets/Filthy Casual Glass.esp'
    'textures/FilthyCasual/Glass/glass-impact-v1.dds' = 'build/glass-assets/textures/FilthyCasual/Glass/glass-impact-v1.dds'
    'textures/FilthyCasual/Glass/glass-flat_n.dds' = 'build/glass-assets/textures/FilthyCasual/Glass/glass-flat_n.dds'
    'textures/FilthyCasual/Glass/glass-impact-v2.dds' = 'build/glass-assets/textures/FilthyCasual/Glass/glass-impact-v2.dds'
    'textures/FilthyCasual/Glass/glass-impact-v3.dds' = 'build/glass-assets/textures/FilthyCasual/Glass/glass-impact-v3.dds'
    'docs/bottle-impacts.md' = 'docs/bottle-impacts.md'
    'docs/PHYSICAL_PARTS.md' = 'docs/PHYSICAL_PARTS.md'
    'README.md' = 'README.md'
    'docs/INSTALL.md' = 'docs/INSTALL.md'
    'docs/FINGER-APPROACH.md' = 'docs/FINGER-APPROACH.md'
    'docs/assets/terminal-banner.svg' = 'docs/assets/terminal-banner.svg'
    'meta.ini' = 'meta.ini'
    'THIRD_PARTY.md' = 'THIRD_PARTY.md'
    'third_party/openxr/LICENSES/Apache-2.0.txt' = 'third_party/openxr/LICENSES/Apache-2.0.txt'
    'third_party/openxr/LICENSES/MIT.txt' = 'third_party/openxr/LICENSES/MIT.txt'
}
# Explicitly licensed controller models plus our generated terminal artwork.
foreach($asset in 'left.mesh','right.mesh','left.png','right.png','robco-terminal.png','robco-compact.png','LICENSE.txt','LICENSE-MGS5VR.txt','provenance.json','filthy-casual-provenance.json'){
 $files['NVSE/Plugins/SeatedControls/Controls/'+$asset]='assets/controls/'+$asset
}
foreach($name in 'controls','weapons','aid','height','driving','flight'){$files['docs/assets/robco-'+$name+'.png']='docs/assets/robco-'+$name+'.png'}
$files['docs/VALIDATION.md']='docs/VALIDATION.md'
$files['docs/PERFORMANCE-AUDIT.md']='docs/PERFORMANCE-AUDIT.md'
$files['docs/CONTROLS-EDITOR.md']='docs/CONTROLS-EDITOR.md'
$files['docs/CONTROLS-PROVIDERS.md']='docs/CONTROLS-PROVIDERS.md'
$files['tools/controls-editor.html']='tools/controls-editor.html'
$files['Configure Controls.cmd']='Configure Controls.cmd'
# Known controller assets and typed starter profiles; original/MIT only.
foreach($controller in 'oculus-touch-v3','meta-quest-touch-plus','meta-quest-touch-pro','valve-index','htc-vive','microsoft-mixed-reality','pico-4','generic-trigger','steam-frame'){
 foreach($file in 'left.mesh','right.mesh','left.png','right.png'){
  $files['NVSE/Plugins/SeatedControls/Controls/'+$controller+'/'+$file]='assets/controls/'+$controller+'/'+$file
 }
}
foreach($file in 'controller-profiles.json','controller-models-provenance.json','LICENSE-webxr-controllers.md'){$files['NVSE/Plugins/SeatedControls/Controls/'+$file]='assets/controls/'+$file}
foreach($id in 'touch','plus','pro','index','vive','wmr','pico','frame','simple'){$files['profiles/controllers/'+$id+'.ini']='profiles/controllers/'+$id+'.ini'}
$files['docs/CONTROLLERS.md']='docs/CONTROLLERS.md'
$files['docs/CURRENT-BETA.md']='docs/CURRENT-BETA.md'
foreach($asset in 'controllers-overview.jpg','controllers-montage-mobile.mp4','filthy-casual-field-manual.png'){$files['docs/assets/'+$asset]='docs/assets/'+$asset}
# Original tutorial assets only: derive the explicit card names from the model,
# never recurse over the game installation or a development staging directory.
$header=[IO.File]::ReadAllText((Join-Path $repo 'reload_tutorial.hpp'))
$section=[regex]::Match($header,'cardNames\[\]=\{([^}]+)\}').Groups[1].Value
$cards=@([regex]::Matches($section,'"([a-z-]+)"')|ForEach-Object {$_.Groups[1].Value})
if($cards.Count -lt 10 -or $cards.Count -gt 64 -or ($cards|Sort-Object -Unique).Count -ne $cards.Count){throw 'Invalid tutorial card allowlist'}
$files['meshes/FilthyCasual/tutorial.nif']='build/tutorial-assets/meshes/FilthyCasual/tutorial.nif'
foreach($card in @($cards)+@('line','flat_n')){
 $name='textures/FilthyCasual/Tutorial/'+$card+'.dds'
 $files[$name]='build/tutorial-assets/'+$name
}
$files['docs/WEAPON-TUTORIAL.md']='docs/WEAPON-TUTORIAL.md'

# Optional vehicle module ships in the same archive; all owned assets are local imports.
$files['NVSE/Plugins/FilthyCasualVehicles.dll']='build/vehicle-vr/FilthyCasualVehicles.dll'
$files['NVSE/Plugins/FilthyCasualVehicles.ini']='vehicle-vr/FilthyCasualVehicles.ini'
$files['vehicle-vr/README.md']='vehicle-vr/README.md'
$files['vehicle-vr/add-radio-local.py']='vehicle-vr/add-radio-local.py'
$files['vehicle-vr/owned_assets.py']='vehicle-vr/owned_assets.py'
$files['vehicle-vr/roadster_tyres.py']='vehicle-vr/roadster_tyres.py'
$files['docs/VEHICLE-CONTROLS-CURRENT.md']='docs/VEHICLE-CONTROLS-CURRENT.md'
$files['NVSE/Plugins/FilthyCasualVehicles/FilthyCasualVehiclesInput.dll']='build/vehicle-vr/FilthyCasualVehiclesInput.dll'
$files['NVSE/Plugins/FilthyCasualVehicles/FilthyCasualVehiclesInput.json']='vehicle-vr/FilthyCasualVehiclesInput.json'
foreach($rel in 'prepare-local.py','requirements-local.txt','import-roadster-local.py','import-fleet-local.py','fit-motorcycle-local.py','steering_rim.py','fleet_catalog.hpp','fleet-seat-fit.json','INSTALL.md'){$files['vehicle-vr/'+$rel]='vehicle-vr/'+$rel}
$files['docs/SETTINGS.md']='docs/SETTINGS.md'
if ($NativeSettings) {
    if ($CoreArchive) { throw 'Native settings needs the matching current core and input layer' }
    $files['NVSE/Plugins/FilthyCasualNativeSettings.dll']='build/eyebot/FilthyCasualNativeSettings.dll'
    $files['menus/prefabs/RobCoEyebot/wrist.xml']='eyebot/general_settings.xml'
    $files['tools/import-native-wrist-theme.py']='tools/import-native-wrist-theme.py'
    $files['docs/NATIVE-SETTINGS.md']='docs/NATIVE-SETTINGS.md'
    foreach($name in 'general','select','back'){
        $files["textures/FilthyCasual/Device/$name.dds"]="assets/device-art/$name.dds"
    }
    foreach($controller in 'oculus-touch-v3','meta-quest-touch-plus','meta-quest-touch-pro','valve-index','htc-vive','microsoft-mixed-reality','pico-4','generic-trigger','steam-frame'){
        foreach($hand in 'left','right'){
            $files["textures/FilthyCasual/Device/$controller-$hand.lcd"]="assets/device-art/$controller-$hand.lcd"
        }
    }
    $files['eyebot/build_content.py']='eyebot/build_content.py'
    $files['eyebot/wrist.xml']='eyebot/wrist.xml'
    $files['eyebot/filthy_tab.xml']='eyebot/filthy_tab.xml'
    $files['eyebot/full_filthy.xml']='eyebot/full_filthy.xml'
    $files['menus/prefabs/RobCoEyebot/full_filthy.xml']='eyebot/full_filthy.xml'
    $files['menus/prefabs/RobCoEyebot/filthy_tab.xml']='eyebot/filthy_tab.xml'
    $deviceFunctions = [ordered]@{
        Wrist = @('BindClick','Click','ReadSticks','ReadTile')
    }
    foreach ($domain in $deviceFunctions.Keys) {
        foreach ($name in $deviceFunctions[$domain]) {
            $source = "eyebot/scripts/$domain/$name.txt"
            $files["NVSE/user_defined_functions/FilthyCasual/$domain/$name.txt"] = $source
            $files[$source] = $source
        }
    }
    $files['pool-vr/equipment_assets.py']='pool-vr/equipment_assets.py'
}
foreach ($name in 'DrainSprintAP','RestoreLight','WheelProfileSave') {
    $files["NVSE/user_defined_functions/FilthyCasual/Player/$name.txt"]="native-scripts/FilthyCasual/Player/$name.txt"
}
foreach ($name in 'AllowCombat','ReadFrequency','ReadVariable','RefreshSeat','SetEnginePitch','SetFrequency','StartEngineDrive','StartEngineIdle','StartSeatIdle','StopEngine','StopSeatIdle','WriteVariable') {
    $files["NVSE/user_defined_functions/FilthyCasual/Vehicles/$name.txt"]="native-scripts/FilthyCasual/Vehicles/$name.txt"
}
foreach ($name in 'Tune','Notify','NotifyOff') {
    $files["NVSE/user_defined_functions/FilthyCasual/Radio/$name.txt"]="native-scripts/FilthyCasual/Radio/$name.txt"
}
$files['docs/COMBINED-TEST.md']='docs/COMBINED-TEST.md'

# Original wrist-lamp geometry/textures. Never include the owned Pip-Boy reference.
$files['meshes/FilthyCasual/wrist-beam.nif']='build/wrist-light-assets/meshes/FilthyCasual/wrist-beam.nif'
if($NativeSettings){
 $files['meshes/FilthyCasual/filthy-wrist-key.nif']='build/wrist-light-assets/meshes/FilthyCasual/filthy-wrist-key.nif'
}
foreach($asset in 'lamp-flat_n','lamp-lens','lamp-olive','lamp-rubber','lamp-steel'){
 $files['textures/FilthyCasual/'+$asset+'.dds']='build/wrist-light-assets/textures/FilthyCasual/'+$asset+'.dds'
}
$files['RELEASE-NOTES.md']='RELEASE-NOTES.md'
$files['docs/SPRINT-WRIST-LIGHT.md']='docs/SPRINT-WRIST-LIGHT.md'
$files['LICENSE']='LICENSE'
$files['licenses/miniz-LICENSE.txt']='third_party/miniz/LICENSE'
$files['Filthy Casual Controls Book.esp']='build/controls-book/Filthy Casual Controls Book.esp'
foreach($model in 'controls-book','controls-book-world'){$files['meshes/FilthyCasual/'+$model+'.nif']='build/controls-book/meshes/FilthyCasual/'+$model+'.nif'}
foreach($page in 0..11){$name='page-{0:D2}.dds' -f $page;$files['textures/FilthyCasual/Book/'+$name]='build/controls-book/textures/FilthyCasual/Book/'+$name}
foreach($name in 'flat_n.dds','binding.dds','page-edges.dds','back-cover.dds'){$files['textures/FilthyCasual/Book/'+$name]='build/controls-book/textures/FilthyCasual/Book/'+$name}
$files['docs/Kupos-Controls.pdf']='outputs/Kupos-Controls.pdf'
$files['docs/CONTROLS-BOOK.md']='docs/CONTROLS-BOOK.md'
$files['docs/FINAL-TEST.md']='docs/FINAL-TEST.md'
foreach($name in 'Bangers-OFL.txt','Kalam-OFL.txt'){$files['licenses/'+$name]='assets/controls-book/fonts/'+$name}
foreach($id in '0005B6CE','0005B6CD','00022103','00103B1B'){
 foreach($prefix in 'Empty-','EmptyDrain-'){$name=$prefix+$id+'.txt';$files['NVSE/user_defined_functions/FilthyCasual/'+$name]='native-scripts/FilthyCasual/'+$name}
}
$files['NVSE/user_defined_functions/FilthyCasual/EmptyState.txt']='native-scripts/FilthyCasual/EmptyState.txt'
if (!$Development) {
    foreach ($name in @($files.Keys)) {
        if ($name -match '^eyebot/|^pool-vr/|^textures/FilthyCasual/Device/(pool|build)\.dds$|\.py$' -or
            ($name.StartsWith('vehicle-vr/') -and $name -ne 'vehicle-vr/INSTALL.md') -or
            $name -in 'docs/COMBINED-TEST.md','docs/CURRENT-BETA.md','docs/FINAL-TEST.md','docs/VEHICLE-CONTROLS-CURRENT.md') {
            $files.Remove($name)
        }
    }
}
$archiveInputs = @{}
$archiveOrigin = $null
if ($RepackFrom) {
    if ($CoreArchive -or $RepackFrom -eq $OutputName) { throw 'Choose a separate source archive to repackage.' }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $originalPath = Join-Path $out $RepackFrom
    $originalZip = [IO.Compression.ZipFile]::OpenRead($originalPath)
    try {
        $reader = [IO.StreamReader]::new($originalZip.GetEntry('manifest.json').Open())
        try { $originalManifest = $reader.ReadToEnd() | ConvertFrom-Json } finally { $reader.Dispose() }
        if ($originalManifest.version -ne $Version -or $originalManifest.nativeSettings -ne [bool]$NativeSettings) {
            throw 'Source archive version or native settings does not match the package.'
        }
        $releaseCopy = @('README.md','RELEASE-NOTES.md','meta.ini','docs/INSTALL.md','docs/NATIVE-SETTINGS.md','docs/SPRINT-WRIST-LIGHT.md','vehicle-vr/INSTALL.md')
        foreach ($name in @($files.Keys)) {
            if ($name -in $releaseCopy) { continue }
            if ($NativeSettings -and ($name -in 'NVSE/Plugins/FilthyCasualNativeSettings.dll','menus/prefabs/RobCoEyebot/wrist.xml')) { continue }
            $entry = $originalZip.GetEntry($name)
            if (!$entry) {
                if ($name.EndsWith('.dll')) { throw "Missing binary in source archive: $name" }
                $files.Remove($name)
                continue
            }
            $expected = @($originalManifest.files | Where-Object { $_.path -eq $name })
            if ($expected.Count -ne 1) { throw "Missing source archive checksum: $name" }
            $stream = $entry.Open()
            $copy = [IO.MemoryStream]::new()
            try {
                $stream.CopyTo($copy)
                $copy.Position = 0
                $hash = (Get-FileHash -InputStream $copy -Algorithm SHA256).Hash
                if ($hash -ne $expected[0].sha256) { throw "Source archive checksum mismatch: $name" }
                $archiveInputs[$name] = @{ bytes = $copy.ToArray(); hash = $hash }
            } finally { $copy.Dispose(); $stream.Dispose() }
        }
        $archiveOrigin = [ordered]@{archive=$RepackFrom; sha256=(Get-FileHash -LiteralPath $originalPath -Algorithm SHA256).Hash}
    } finally { $originalZip.Dispose() }
}
# A targeted vehicle hotfix can retain an already released core without
# overwriting the developer's current build outputs.
$coreOrigin = $null
if ($CoreArchive) {
    if ($CoreArchive -notmatch '^[A-Za-z0-9._-]+\.zip$') { throw 'Invalid core archive name' }
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $corePath = Join-Path $out $CoreArchive
    $coreZip = [System.IO.Compression.ZipFile]::OpenRead($corePath)
    try {
        $reader = New-Object IO.StreamReader($coreZip.GetEntry('manifest.json').Open())
        try { $coreManifest = $reader.ReadToEnd() | ConvertFrom-Json } finally { $reader.Dispose() }
        foreach ($entryName in 'NVSE/Plugins/SeatedControls.dll','NVSE/Plugins/SeatedControls/SeatedInput.dll') {
            $entry = $coreZip.GetEntry($entryName)
            if (!$entry) { throw "Missing released core entry: $entryName" }
            $relative = 'work/package-core/' + [IO.Path]::GetFileName($entryName)
            $destination = Join-Path $repo $relative
            [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destination)) | Out-Null
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,$destination,$true)
            $expected = @($coreManifest.files | Where-Object { $_.path -eq $entryName })
            if ($expected.Count -ne 1 -or (Get-FileHash $destination -Algorithm SHA256).Hash -ne $expected[0].sha256) { throw 'Released core checksum mismatch' }
            $files[$entryName] = $relative
        }
        $coreOrigin = [ordered]@{archive=$CoreArchive; sha256=(Get-FileHash $corePath -Algorithm SHA256).Hash; version=$coreManifest.version}
    } finally { $coreZip.Dispose() }
}
$names = @($files.Keys | Sort-Object)
foreach ($name in $names) {
    $source = Join-Path $repo $files[$name]
    if (!$archiveInputs.ContainsKey($name) -and !(Test-Path -LiteralPath $source -PathType Leaf)) {
        throw "Missing package input: $($files[$name]). Run build.cmd first if a DLL is missing."
    }
}
$sourceCommit = git --work-tree=$repo --git-dir="$repo/.git" rev-parse HEAD
if($ReleaseCommit){if($ReleaseCommit -notmatch '^[0-9a-f]{40}$'){throw 'Invalid release commit'};$sourceCommit=$ReleaseCommit}
if ($LASTEXITCODE -ne 0) { throw 'Could not identify source commit.' }
$sourceChanges = @(git --work-tree=$repo --git-dir="$repo/.git" status --porcelain --untracked-files=normal)
if ($LASTEXITCODE -ne 0) { throw 'Could not identify source working-tree state.' }
$manifest = [ordered]@{
    addon = 'Filthy Casual TTR'
    version = $Version
    architecture = 'x86'
    coreOrigin = $coreOrigin
    archiveOrigin = $archiveOrigin
    channel = $(if($Development){'development'}else{'release-candidate'})
    features = @('optional-vehicles-bundled','paged-feature-setup','roomier-settings','pointer-and-stick-settings','robco-controls-editor','quest-touch-plus-3d','runtime-remapping','eight-profiles','mode-aware-providers','offline-editor','shared-robco-overlays','native-magazine-recovery','typed-ini-bindings','controller-profiles','70-input-sources','steam-frame-community-test','mouth-head-space-fix','separate-seat-memory','manual-recovered-magazine-chamber','native-glass-projection','adjustable-walk-run-sprint-zones','optional-sprint-start-notice','knuckle-lamp-coiled-lead','controls-book-12-pages','native-consumption-empties','independent-feature-opt-in','wrist-guided-light','fixed-pipboy-socket-coiled-lead','death-load-rearm')
    nativeSettings = [bool]$NativeSettings
    tutorialDefault = 'off'
    optionalFeaturesDefault = 'unchecked on fresh install; existing choices preserved'
    controlsBook = '12 pages; optional left-hand reader and native world pickup'
    diagnostics = 'separate optional MO2 download, not bundled'
    tutorialCards = $cards.Count
    supportedTTWVR = '119A085A5B0101F0618B8E076A421B4B89E30D72D9B6EAE874F4E5AF7BD3FB27'
    sourceCommit = "$sourceCommit".Trim()
    sourceDirty = (!$ReleaseCommit -and $sourceChanges.Count -gt 0)
    files = @($names | ForEach-Object {
        [ordered]@{
            path = $_
            sha256 = $(if ($archiveInputs.ContainsKey($_)) { $archiveInputs[$_].hash } else {
                (Get-FileHash -LiteralPath (Join-Path $repo $files[$_]) -Algorithm SHA256).Hash
            })
        }
    })
}
$manifestText = ($manifest | ConvertTo-Json -Depth 5) + "`n"
$utf8 = New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName System.IO.Compression
New-Item -ItemType Directory -Force -Path $out | Out-Null
$destination = Join-Path $out $OutputName
$temporary = Join-Path $out ('package-' + [guid]::NewGuid().ToString('N') + '.tmp')
# Fixed ordering and timestamps make identical inputs produce identical ZIPs
# under the same compression runtime. No file creation times enter the archive.
$timestamp = [DateTimeOffset]::new(2000, 1, 1, 0, 0, 0, [TimeSpan]::Zero)
$stream = $null
$archive = $null
try {
    $stream = [System.IO.File]::Open($temporary, [System.IO.FileMode]::CreateNew)
    $archive = [System.IO.Compression.ZipArchive]::new($stream, [System.IO.Compression.ZipArchiveMode]::Create, $true)
    foreach ($name in @(@($names) + 'manifest.json' | Sort-Object)) {
        $entry = $archive.CreateEntry($name, [System.IO.Compression.CompressionLevel]::Optimal)
        $entry.LastWriteTime = $timestamp
        $entryStream = $entry.Open()
        try {
            if ($name -eq 'manifest.json') {
                $bytes = $utf8.GetBytes($manifestText)
                $entryStream.Write($bytes, 0, $bytes.Length)
            } elseif ($archiveInputs.ContainsKey($name)) {
                $bytes = $archiveInputs[$name].bytes
                $entryStream.Write($bytes, 0, $bytes.Length)
            } else {
                $inputStream = [System.IO.File]::OpenRead((Join-Path $repo $files[$name]))
                try { $inputStream.CopyTo($entryStream) } finally { $inputStream.Dispose() }
            }
        } finally { $entryStream.Dispose() }
    }
    $archive.Dispose()
    $archive = $null
    $stream.Dispose()
    $stream = $null
    Move-Item -LiteralPath $temporary -Destination $destination -Force
    [System.IO.File]::WriteAllText((Join-Path $out 'manifest.json'), $manifestText, $utf8)
} finally {
    if ($null -ne $archive) { $archive.Dispose() }
    if ($null -ne $stream) { $stream.Dispose() }
    # Only the explicitly created temporary file can be removed; never recurse.
    if (Test-Path -LiteralPath $temporary -PathType Leaf) { Remove-Item -LiteralPath $temporary -Force }
}
Write-Output $destination
