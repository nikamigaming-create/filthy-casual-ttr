# TTR persists calibration outside MO2. Keep each owned QA run transactional.
function Backup-TtrSharedState([string]$Path,[string]$EvidenceDirectory) {
 [IO.Directory]::CreateDirectory($EvidenceDirectory)|Out-Null
 $present=[IO.File]::Exists($Path)
 $bytes=if($present){[IO.File]::ReadAllBytes($Path)}else{[byte[]]@()}
 if($present){[IO.File]::WriteAllBytes((Join-Path $EvidenceDirectory 'before.state'),$bytes)}
 return [pscustomobject]@{Path=$Path;Present=$present;Bytes=$bytes;EvidenceDirectory=$EvidenceDirectory}
}
function Restore-TtrSharedState($Snapshot) {
 if([IO.File]::Exists($Snapshot.Path)){
  [IO.File]::Copy($Snapshot.Path,(Join-Path $Snapshot.EvidenceDirectory 'after-qa.state'),$true)
 }
 if($Snapshot.Present){
  [IO.File]::WriteAllBytes($Snapshot.Path,[byte[]]$Snapshot.Bytes)
  $actual=[Convert]::ToBase64String([IO.File]::ReadAllBytes($Snapshot.Path))
  if($actual -ne [Convert]::ToBase64String([byte[]]$Snapshot.Bytes)){throw 'TTR shared calibration restoration failed'}
 }elseif([IO.File]::Exists($Snapshot.Path)){
  # Only this exact newly-created file; its bytes are preserved above.
  [IO.File]::Delete($Snapshot.Path)
 }
}
