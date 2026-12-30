function Invoke-Eyebot([string]$name){
 Send-Game ('Call ({{ref bot}} => DispatchEvent "RobCo:Eyebot{0}" (ar_Map "device"::bot)) (player.AuxVarGetRef "*FCCrashBot")' -f $name) | Out-Null
}
function Start-RoadsideCamera($number,$cx,$cy,$cz){
 $script:roadFilm=Join-Path $script:Repo 'work/roadside-eyebot'
 [void][IO.Directory]::CreateDirectory($script:roadFilm)
 Send-Game 'player.AuxVarSetRef "*FCCrashBot" (GetFormFromMod "RobCo Eyebot.esp" "000802")' | Out-Null
 $bot='{0:X8}' -f [int](Get-Native 'player.AuxVarGetRef "*FCCrashBot"')
 Send-Game 'Call (CompileScript "FilthyCasual/Eyebot/Deploy.txt") (player.AuxVarGetRef "*FCCrashBot")' | Out-Null
 Start-Sleep -Milliseconds 850
 $side=@(0,-700,-490,-910)[$number]
 $along=@(0,250,-50,470)[$number]
 $heading=[Math]::Atan2($along,$side)*180/[Math]::PI
 $move='Call (CompileScript "FilthyCasual/Eyebot/Move.txt") (GetFormFromMod "RobCo Eyebot.esp" "000802") ({0:F2}) ({1:F2}) ({2:F2}) ({3:F2}) 0' -f ($cx+$along),($cy+$side),($cz+125),$heading
 Send-Game $move | Out-Null
 $read='Call (CompileScript "FCQACoursePosition.txt") (GetFormFromMod "RobCo Eyebot.esp" "000802") 0'
 $dx=(Get-Native $read)-($cx+$along)
 Assert-Equal ([Math]::Abs($dx) -lt 8) $true 'Authored recorder reached the roadside position'
 Start-Sleep -Milliseconds 550
 Invoke-Eyebot Place
 Invoke-Eyebot Stay
 $script:takeStart=[datetime]::UtcNow
 Invoke-Eyebot Snap
 Start-Sleep -Milliseconds 650
 $snap=Get-Item "$script:Session/eyebot-native-snapshot.json" -ErrorAction Stop
 if($snap.LastWriteTimeUtc -lt $script:takeStart){throw 'Roadside Eyebot produced no new snapshot'}
 $photo=Get-Content $snap.FullName -Raw|ConvertFrom-Json
 if(!$photo.rendered -or !$photo.savedProof){throw ("Eyebot snapshot failed at stage "+$photo.status)}
 Copy-Item $snap.FullName "$script:roadFilm/snap-$number.json"
 Copy-Item "$script:Session/eyebot-native-snapshot.bmp" "$script:roadFilm/snap-$number.bmp"
 Invoke-Eyebot Record
 Start-Sleep -Milliseconds 400
}
function Stop-RoadsideCamera($number){
 Invoke-Eyebot Recall
 Copy-Item "$script:Session/eyebot-native-capture.json" "$script:roadFilm/trace-$number.json"
 $existing=Join-Path $script:Session 'eyebot-native-export.mp4'
 if(Test-Path -LiteralPath $existing){
    Move-Item -LiteralPath $existing -Destination (Join-Path $script:roadFilm ("previous-"+[guid]::NewGuid()+".mp4"))
 }
 $saveTime=[datetime]::UtcNow
 Invoke-Eyebot Save
 $status=Join-Path $script:Session 'eyebot-export-status.json'
 $until=$saveTime.AddSeconds(42)
 do{Start-Sleep -Milliseconds 250; $report=Get-Item $status -ErrorAction SilentlyContinue}until(($report -and $report.LastWriteTimeUtc -ge $saveTime) -or [datetime]::UtcNow -gt $until)
 if(!$report -or $report.LastWriteTimeUtc -lt $saveTime){throw 'No current Eyebot export result'}
 $saved=Get-Content $status -Raw|ConvertFrom-Json
 Assert-Equal $saved.status 0 'Eyebot exported this impact'
 Assert-Equal ($saved.frames -gt 20 -and $saved.restoredFrames -eq $saved.frames) $true 'Movie contains multiple restored scene frames'
 Copy-Item "$script:Session/eyebot-native-export.mp4" "$script:roadFilm/crash-$number.mp4" -Force
}
