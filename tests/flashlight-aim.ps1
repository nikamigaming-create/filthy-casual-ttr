function Aim-Lamp([double[]]$target,[scriptblock]$readLamp={ (Get-Addon).wristLight },
                  [string]$position='-.67 .79 -.33',[double]$yaw=18,[double]$pitch=32,[double]$roll=0){
 function Measure-Pose([double]$a,[double]$b){
  Send-XR ("hand l to grip $position {0:F2} {1:F2} {2:F2} 0" -f $a,$b,$roll)
  Start-Sleep -Milliseconds 320
  $lamp=& $readLamp
  $o=$lamp.origin
  $d=$lamp.direction
  $dx=$target[0]-[double]$o[0];$dy=$target[1]-[double]$o[1];$dz=$target[2]-[double]$o[2]
  $az=([math]::Atan2($dx,$dy)-[math]::Atan2([double]$d[0],[double]$d[1]))*57.29578
  $el=([math]::Atan2($dz,[math]::Sqrt($dx*$dx+$dy*$dy))-[math]::Asin([double]$d[2]))*57.29578
  return [pscustomobject]@{a=(($az+540)%360)-180;b=$el}
 }
 for($j=0;$j -lt 7;$j++){
   $q=Measure-Pose $yaw $pitch
   if([math]::Abs($q.a)+[math]::Abs($q.b) -lt 2.0){break}
   $x=Measure-Pose ($yaw+4) $pitch;$y=Measure-Pose $yaw ($pitch+4)
   $ax=($x.a-$q.a)/4;$bx=($x.b-$q.b)/4;$ay=($y.a-$q.a)/4;$by=($y.b-$q.b)/4
   $det=$ax*$by-$ay*$bx;if([math]::Abs($det) -lt .02){break}
   $yaw-=[math]::Max(-50,[math]::Min(50,(($by*$q.a-$ay*$q.b)/$det)))
   $pitch-=[math]::Max(-50,[math]::Min(50,(($ax*$q.b-$bx*$q.a)/$det)))
 }
 $q=Measure-Pose $yaw $pitch
 return [pscustomobject]@{yaw=$yaw;pitch=$pitch;error=[math]::Abs($q.a)+[math]::Abs($q.b)}
}
