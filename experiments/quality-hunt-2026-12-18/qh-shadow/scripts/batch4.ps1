# Lane qh-shadow, render batch 4 (the coordinator's request after the review of qh-compute): every four-shot group of
# the repeat set alone (restoration off), so that the engine's averaging can be compared with the groups it averages
# and with an average registered locally by this lane. Groups 2 and 3 exist as p1a-mean and p1b-mean.
$R = 'C:\strehl-scratch\impl\wt\qh-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts\render.py'
$X = 'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
$A = 'C:\strehl-scratch\impl\qh-shadow\arms'
$L = 'C:\strehl-scratch\impl\qh-shadow\logs'
foreach ($g in 1, 4, 5, 6, 11, 12, 13, 14, 15, 16) {
  $tag = "g$g-off"
  if (Test-Path "C:\strehl-scratch\impl\qh-shadow\render\$tag\sha256.txt") { "$tag done already"; continue }
  & python -I $R $tag $X "$A\g$g" 'STREHL_OPTICAL_RESTORE=off' *> "$L\r-$tag.log"
  "$tag exit $LASTEXITCODE $(Get-Content "$L\r-$tag.log" -Tail 1)"
  if ($LASTEXITCODE -eq 5 -or $LASTEXITCODE -eq 3) { "stopping the batch"; break }
}
