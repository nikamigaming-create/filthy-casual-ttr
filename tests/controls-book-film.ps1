$script:BookFilm=$true
try{. "$PSScriptRoot\controls-book-pickup.ps1"}
finally{
 if($script:BookRecorder -and !$script:BookRecorder.HasExited){Stop-Process -Id $script:BookRecorder.Id -Force}
}
