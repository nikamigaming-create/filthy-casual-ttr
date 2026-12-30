# Render to a private file. Never redirect the user's sound device or microphone.
param([ValidateSet('Mark')][string]$Voice = 'Mark')
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$folder = Join-Path (Split-Path $PSScriptRoot) 'work/easy-pete'
New-Item -ItemType Directory -Path $folder -Force | Out-Null
$phrases = [ordered]@{
    return = "I'm <emphasis level='strong'>back</emphasis>, baby!"
    forty = "I'm <emphasis level='strong'>forty percent</emphasis> Pete!"
    plan = "I'll build my <emphasis level='strong'>own</emphasis> Strip!"
    cards = "With <emphasis level='strong'>blackjack!</emphasis>"
    company = "And hookers!"
    metal = "Bite my <emphasis level='strong'>shiny</emphasis> metal ass!"
    laugh = "<prosody rate='+8%'>Ha, ha, ha!</prosody>"
}
$speaker = [System.Speech.Synthesis.SpeechSynthesizer]::new()
try {
    $speaker.SelectVoice("Microsoft $Voice")
    Write-Output $speaker.Voice.Name
    $token = 'FCEasyPeasyVoice'
    Register-ObjectEvent -InputObject $speaker -EventName VisemeReached -SourceIdentifier $token | Out-Null
    foreach ($entry in $phrases.GetEnumerator()) {
        $name = $entry.Key
        $speaker.SetOutputToWaveFile((Join-Path $folder "$name.wav"))
        $sentence = "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>$($entry.Value)</speak>"
        $speaker.SpeakSsml($sentence)
        $speaker.SetOutputToNull()
        $events = @(Get-Event -SourceIdentifier $token)
        $keys = foreach ($ev in $events) {
            $viseme = $ev.SourceEventArgs
            @($viseme.AudioPosition.Ticks, $viseme.Duration.Ticks, $viseme.Viseme) -join ','
            Remove-Event -EventIdentifier $ev.EventIdentifier
        }
        if ($events.Count -lt 2) { throw "Voice returned no mouth cues for $name" }
        Set-Content -LiteralPath (Join-Path $folder "$name.vis") -Value $keys -Encoding ascii
        Write-Output "$name $($events.Count) mouth cues"
    }
}
finally {
    Unregister-Event -SourceIdentifier $token -ErrorAction SilentlyContinue
    $speaker.Dispose()
}
