param(
 [string]$OriginalModPath,
 [string]$GameDataPath,
 [string]$Destination = $PSScriptRoot,
 [string]$Python
)
$ErrorActionPreference = 'Stop'
function Choose-Folder([string]$Description) {
 Add-Type -AssemblyName System.Windows.Forms
 $picker = New-Object System.Windows.Forms.FolderBrowserDialog
 $picker.Description = $Description
 try {
  if($picker.ShowDialog() -ne 'OK'){throw 'Setup cancelled. No generated files installed.'}
  return $picker.SelectedPath
 } finally {$picker.Dispose()}
}
if(!$OriginalModPath){$OriginalModPath = Choose-Folder 'Choose the ORIGINAL Pool Tables Of The Mojave v4 folder containing Pool Table Minigame.esp.'}
if(!$GameDataPath){$GameDataPath = Choose-Folder 'Choose Fallout New Vegas Data containing FalloutNV.esm and Fallout - Meshes.bsa.'}
$source = (Resolve-Path -LiteralPath $OriginalModPath).Path
$gameData = (Resolve-Path -LiteralPath $GameDataPath).Path
$dest = [IO.Path]::GetFullPath($Destination)
if(!(Test-Path -LiteralPath (Join-Path $source 'Pool Table Minigame.esp'))){throw 'The original pool mod folder must contain Pool Table Minigame.esp.'}
foreach($name in @('FalloutNV.esm','Fallout - Meshes.bsa')){
 if(!(Test-Path -LiteralPath (Join-Path $gameData $name))){throw "Game Data is missing $name."}
}
$pythonArgs = @()
if($Python){$pythonExe = (Get-Command $Python -ErrorAction Stop).Source}
elseif(Get-Command py.exe -ErrorAction SilentlyContinue){$pythonExe = (Get-Command py.exe).Source; $pythonArgs = @('-3')}
elseif(Get-Command python.exe -ErrorAction SilentlyContinue){$pythonExe = (Get-Command python.exe).Source}
else {throw 'Python 3 is required. Install Python 3, then install numpy and PyFFI as described in README.md.'}
& $pythonExe @pythonArgs -B -c 'import sys; assert sys.version_info >= (3,10); import time; time.clock=time.perf_counter; import numpy; from pyffi.formats.nif import NifFormat'
if($LASTEXITCODE -ne 0){throw 'Python dependencies are missing or incompatible. Run: py -3 -m pip install numpy PyFFI. Then rerun setup. Python 3.11 is the tested importer version.'}
& $pythonExe @pythonArgs -B (Join-Path $PSScriptRoot 'setup\import_pool.py') --upstream $source --game-data $gameData --destination $dest
if($LASTEXITCODE -ne 0){throw 'Local import failed. Read the error above. The original game and original pool mod were not modified.'}
Write-Output 'Setup complete. In MO2 enable Filthy Casual Pool.esp and Filthy Casual Pool Equipment.esp, keeping Pool Table Minigame.esp enabled.'
