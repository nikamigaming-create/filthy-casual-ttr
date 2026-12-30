$takes=if($env:FC_CRASH_TAKE -match '^[123]$'){[int]$env:FC_CRASH_TAKE}else{1..3}
foreach($number in $takes){
 & "$PSScriptRoot/roadster-ramp-and-impact.ps1" -Impact -Take $number
}
