function Frame {
 $a=Get-Addon;$l=$a.nativeGripPoints[0];$r=$a.nativeGripPoints[1];$tl=$a.nativeGripTracking[0];$tr=$a.nativeGripTracking[1]
 $dx=$r[0]-$l[0];$dy=$r[1]-$l[1];$len=[Math]::Sqrt($dx*$dx+$dy*$dy);if($len -lt 20){throw 'No valid walking basis'}
 $rx=$dx/$len;$ry=$dy/$len;$fx=-$ry;$fy=$rx;$u=$len/($tr[0]-$tl[0]);$h=$a.nativeHeadTracking
 return @{rx=$rx;ry=$ry;fx=$fx;fy=$fy;u=$u;x=($l[0]+($h[0]-$tl[0])*$u*$rx-($h[2]-$tl[2])*$u*$fx);y=($l[1]+($h[0]-$tl[0])*$u*$ry-($h[2]-$tl[2])*$u*$fy);z=($l[2]+($h[1]-$tl[1])*$u)}
}
function Face([double]$X,[double]$Y,[double]$Z,[int]$Ms=1400,[double]$MinPitch=-35){
 $f=Frame;$dx=$X-$f.x;$dy=$Y-$f.y;$right=$dx*$f.rx+$dy*$f.ry;$fore=$dx*$f.fx+$dy*$f.fy
 $yaw=[Math]::Atan2(-$right,$fore)*180/[Math]::PI;$pitch=[Math]::Atan2($Z-$f.z,[Math]::Sqrt($dx*$dx+$dy*$dy))*180/[Math]::PI
 $pitch=[Math]::Clamp($pitch,$MinPitch,25)
 Send-XR @(("head to 0 1.1 0 {0:F4} {1:F4} 0 {2}" -f $yaw,$pitch,$Ms));return $yaw
}
function Walk([double]$X,[double]$Y,[double]$LookX,[double]$LookY,[double]$LookZ,[int]$Limit=15){
 $clock=[Diagnostics.Stopwatch]::StartNew();$last=1e10;$stuck=0;$detours=0;$lastPos=$null
 try {
  while($clock.Elapsed.TotalSeconds -lt $Limit){
   $f=Frame;if($lastPos -and ([Math]::Abs($f.x-$lastPos.x)+[Math]::Abs($f.y-$lastPos.y) -gt 1000)){throw 'Unexpected player relocation during walk'};$lastPos=$f;$dx=$X-$f.x;$dy=$Y-$f.y;$dist=[Math]::Sqrt($dx*$dx+$dy*$dy)
   if($dist -lt 45){return}
   $yaw=Face $LookX $LookY $LookZ 650;$a=$yaw*[Math]::PI/180
   $rx=$f.rx*[Math]::Cos($a)+$f.fx*[Math]::Sin($a);$ry=$f.ry*[Math]::Cos($a)+$f.fy*[Math]::Sin($a)
   $fx=$f.fx*[Math]::Cos($a)-$f.rx*[Math]::Sin($a);$fy=$f.fy*[Math]::Cos($a)-$f.ry*[Math]::Sin($a)
   $speed=[Math]::Min(.42,[Math]::Max(.2,$dist/500));$sx=($dx*$rx+$dy*$ry)/$dist*$speed;$sy=($dx*$fx+$dy*$fy)/$dist*$speed
   Send-XR @(("stick l {0:F4} {1:F4}" -f $sx,$sy));Start-Sleep -Milliseconds 450
   $stuck=if($dist -gt $last-8){$stuck+1}else{0};$last=$dist
   if($stuck -ge 5){
    if($detours -ge 2){throw "Walking blocked near $($f.x),$($f.y); target $X,$Y"}
    Write-Output 'Native obstacle detour';$side=if($detours -eq 0){.45}else{-.45};Send-XR @("stick l $side 0");Start-Sleep -Milliseconds 1200;Send-XR @('stick l 0 0');$detours++;$stuck=0;$last=1e10
   }
  }
  throw "Walking exceeded its bounded time to $X,$Y"
 } finally {Send-XR @('stick l 0 0')}
}
