param(
 [string]$GamePath='',
 [string]$OutputDirectory='',
 [switch]$TraceLaunch
)
$ErrorActionPreference='Stop'
if(!$GamePath){$GamePath=Read-Host 'Fallout New Vegas folder (contains FalloutNV.exe)'}
$GamePath=(Resolve-Path -LiteralPath $GamePath.Trim('"')).Path
if(!(Test-Path -LiteralPath (Join-Path $GamePath 'FalloutNV.exe'))){throw 'FalloutNV.exe was not found in that folder.'}
if(!$OutputDirectory){$OutputDirectory=Join-Path ([Environment]::GetFolderPath('Desktop')) ('FilthyCasuals-Support-'+[DateTime]::Now.ToString('yyyyMMdd-HHmmss'))}
if(Test-Path -LiteralPath $OutputDirectory){throw 'Output folder already exists; choose a new folder.'}
New-Item -ItemType Directory -Path $OutputDirectory | Out-Null
$report=[Collections.Generic.List[string]]::new()
$report.Add('Filthy Casuals support collection: '+[DateTime]::Now.ToString('o'))
$report.Add('Game path: '+$GamePath)
$report.Add('Collector process bits: '+([IntPtr]::Size*8))
$report.Add('Run through the same MO2 profile to include its virtual files.')
foreach($name in 'XR_RUNTIME_JSON','XR_API_LAYER_PATH','XR_ENABLE_API_LAYERS','XR_DISABLE_API_LAYERS'){
 $report.Add($name+'='+[Environment]::GetEnvironmentVariable($name,'Process'))
}
foreach($view in [Microsoft.Win32.RegistryView]::Registry32,[Microsoft.Win32.RegistryView]::Registry64){
 foreach($hive in [Microsoft.Win32.RegistryHive]::LocalMachine,[Microsoft.Win32.RegistryHive]::CurrentUser){
  $base=$null;$key=$null
  try{$base=[Microsoft.Win32.RegistryKey]::OpenBaseKey($hive,$view);$key=$base.OpenSubKey('SOFTWARE\Khronos\OpenXR\1');if($key){$report.Add("$hive/$view ActiveRuntime="+$key.GetValue('ActiveRuntime',''))}}
  catch{$report.Add("Runtime registry read failed: $hive/$view")}
  finally{if($key){$key.Dispose()};if($base){$base.Dispose()}}
 }
}
$files=@('FalloutNV.exe','nvse_loader.exe','openxr_loader.dll','openvr_api.dll','Data\NVSE\Plugins\TTWVR.dll','Data\NVSE\Plugins\SeatedControls.dll','Data\NVSE\Plugins\SeatedControls\SeatedInput.dll','Data\NVSE\Plugins\SeatedControls\SeatedInput.json')
foreach($relative in $files){
 $file=Join-Path $GamePath $relative
 if(Test-Path -LiteralPath $file){$item=Get-Item -LiteralPath $file;$report.Add($relative+' | bytes='+$item.Length+' | SHA256='+(Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash)}
 else{$report.Add('MISSING: '+$relative)}
}
[IO.File]::WriteAllLines((Join-Path $OutputDirectory 'environment-and-files.txt'),$report)
if($TraceLaunch){
 if(Get-Process FalloutNV -ErrorAction SilentlyContinue){throw 'Game is already running. Close it normally before tracing a launch.'}
 $loader=Join-Path $GamePath 'nvse_loader.exe'
 if(!(Test-Path -LiteralPath $loader)){throw 'nvse_loader.exe was not found.'}
 $previous=[Environment]::GetEnvironmentVariable('XR_LOADER_DEBUG','Process')
 try{
  $env:XR_LOADER_DEBUG='all'
  Start-Process -FilePath $loader -WorkingDirectory $GamePath -RedirectStandardOutput (Join-Path $OutputDirectory 'xr-loader-stdout.txt') -RedirectStandardError (Join-Path $OutputDirectory 'xr-loader-stderr.txt') | Out-Null
 }finally{[Environment]::SetEnvironmentVariable('XR_LOADER_DEBUG',$previous,'Process')}
 Write-Host 'Reproduce once, then quit the game normally. No runtime or registry setting was changed.'
 Read-Host 'Press Enter after quitting to collect the resulting logs' | Out-Null
}
$logs=@('SeatedControls.log','nvse.log','nvse_loader.log','nvse_steam_loader.log','FilthyCasualVehicles.log','FilthyCasualSettlements.log','FilthyCasualEnclave.log','falloutnv_error.log','Data\NVSE\Plugins\SeatedControls.ini','Data\NVSE\Plugins\SeatedControls.ini.features.ini','Data\NVSE\Plugins\SeatedControls\SeatedInput.json')
foreach($relative in $logs){
 $source=Join-Path $GamePath $relative
 if(Test-Path -LiteralPath $source){
  $destination=Join-Path $OutputDirectory $relative
  New-Item -ItemType Directory -Force (Split-Path $destination -Parent) | Out-Null
  Copy-Item -LiteralPath $source -Destination $destination
 }
}
Compress-Archive -Path (Join-Path $OutputDirectory '*') -DestinationPath ($OutputDirectory+'.zip')
Write-Host ('Created '+$OutputDirectory+'.zip')
Write-Host 'Review before sharing: contains local paths, mod settings and game logs; no saves or DLLs.'
