param([string]$exe, [string]$tag, [string]$test = 'qfh_measure')
# Runs one ignored harness test on the subjects given in $subjects, one log per subject.
$subjects = [ordered]@{
  'moth'                  = @('C:\Users\chris\Pictures\Strehl\strehl-1796662060204-26336-0\master.tiff', 'moth')
  'green-gold-scarab-lib' = @('C:\Users\chris\Pictures\Strehl\strehl-1796517716087-30520-0\master.tiff', 'green-gold-scarab')
  'green-gold-scarab'     = @('C:\strehl-scratch\impl\restack\green-gold-scarab\master.tiff', 'green-gold-scarab')
  'green-scarab'          =@('C:\strehl-scratch\impl\restack\green-scarab\master.tiff', 'green-scarab')
  'dragonfly'             = @('C:\strehl-scratch\impl\restack\dragonfly\master.tiff', 'dragonfly')
  'glitter-weevil'        = @('C:\strehl-scratch\impl\restack\glitter-weevil\master.tiff', 'glitter-weevil')
}
$only = $env:QFH_ONLY
Remove-Item Env:\STREHL_HDR_CURVE_NEGATIVE -ErrorAction SilentlyContinue
foreach ($k in $subjects.Keys) {
  if ($only -and -not ($only.Split(',') -contains $k)) { continue }
  if (Test-Path C:\strehl-scratch\impl\locks\quiet.flag) { 'quiet flag present; stopping'; exit 3 }
  $env:QFH_MASTER = $subjects[$k][0]
  $env:QFH_RECIPE = "C:\strehl-scratch\impl\qf-hdrneg\recipes\$($subjects[$k][1]).json"
  $env:QFH_OUT = "C:\strehl-scratch\impl\qf-hdrneg\harness\$tag-$k"
  New-Item -ItemType Directory -Force $env:QFH_OUT | Out-Null
  $log = "C:\strehl-scratch\impl\qf-hdrneg\logs\$tag-$k.log"
  & $exe $test --ignored --nocapture --test-threads=1 *> $log
  "$k exit $LASTEXITCODE" | Add-Content $log
  "$k exit $LASTEXITCODE"
}
