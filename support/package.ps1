param([string]$LoggerDll='')
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot -Parent
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem
$destination=Join-Path $repo 'outputs\Filthy-Casuals-Support-Logger.zip'
$stream=[IO.File]::Open($destination,[IO.FileMode]::Create,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
if(!$LoggerDll){$LoggerDll=Join-Path $repo 'build\support\000_FilthyCasualsSupport.dll'}
$archive=[IO.Compression.ZipArchive]::new($stream,[IO.Compression.ZipArchiveMode]::Create)
try{
 foreach($pair in @(
  @('NVSE/Plugins/000_FilthyCasualsSupport.dll','build\support\000_FilthyCasualsSupport.dll'),
  @('Support-Logger-README.txt','support\README.txt'),
  @('Support-Logger-LICENSE.txt','LICENSE'),
  @('fomod/info.xml','support\fomod\info.xml'),
  @('fomod/ModuleConfig.xml','support\fomod\ModuleConfig.xml')
 )){[IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive,$(if($pair[0] -eq 'NVSE/Plugins/000_FilthyCasualsSupport.dll'){$LoggerDll}else{Join-Path $repo $pair[1]}),$pair[0])|Out-Null}
}finally{$archive.Dispose();$stream.Dispose()}
Get-Item -LiteralPath $destination | Select-Object FullName,Length
Get-FileHash -LiteralPath $destination -Algorithm SHA256
