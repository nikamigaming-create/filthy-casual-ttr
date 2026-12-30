param([Parameter(Mandatory)][string]$StatePath, [switch]$ShowMarkers, [switch]$Unplaced)

# Native TTR format. The four columns after the slot number are forward,
# right, up, and radius in metres. Slot 4 is the crossing.
$slots = @'
[SavedSlots]
1=1 0.46 -0.250 -0.245 0.047
2=2 0.46 -0.155 -0.147 0.047
3=3 0.46 -0.155 -0.343 0.047
4=4 0.46 0.000 -0.201 0.045
5=5 0.46 0.155 -0.147 0.047
6=6 0.46 0.250 -0.245 0.047
7=7 0.46 0.155 -0.343 0.047
8=8 0.46 0.000 -0.289 0.045
9=bone 1 chest 0.1664 0.5243 0.250
10=bone 2 chest 0.2644 0.5243 0.155
11=bone 3 chest 0.0684 0.5243 0.155
12=bone 4 chest 0.2104 0.5243 0.000
13=bone 5 chest 0.2644 0.5243 -0.155
14=bone 6 chest 0.1664 0.5243 -0.250
15=bone 7 chest 0.0684 0.5243 -0.155
16=bone 8 chest 0.1224 0.5243 0.000
[SavedSlotsOn]
1=on 1 1 1 1 1 1 1 1
2=show 0
'@
if ($ShowMarkers) { $slots = $slots.Replace('2=show 0','2=show 1') }
if ($Unplaced) {
    $slots = $slots -replace '0\.5243', '0.4350'
    $slots = $slots -replace '0\.46 ', '0.37 '
}
$value = [IO.File]::ReadAllText($StatePath)
$value = [regex]::Replace($value,'(?m)^\[SavedSlots(?:On)?\]\r?\n(?:[^\[]*?)(?=^\[|\z)','')
[IO.File]::WriteAllText($StatePath, $value.TrimEnd()+"`r`n"+$slots+"`r`n")
