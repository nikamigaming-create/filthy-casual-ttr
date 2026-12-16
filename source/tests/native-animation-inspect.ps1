. "$PSScriptRoot\runtime-helpers.ps1"
& python 'C:\Users\Developer\Documents\Codex\2026-11-07\ho\read-native-animation.py'
if($LASTEXITCODE){throw 'Native code read failed'}
