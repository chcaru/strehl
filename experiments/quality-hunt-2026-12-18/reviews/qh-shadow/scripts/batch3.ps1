# Review of qh-shadow, render batch 3 (test 3): single planes of the close-up, base group only, restoration off:
# plane 47 (the eye sharp at its edge), 30 (between), 12 (the pronotum sharp). c19, one at a time under gpu.lock.
$R = 'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\reviews\qh-shadow\scripts\render.py'
$X = 'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
$AR = 'C:\strehl-scratch\impl\qh-review-shadow\arms'
$L = 'C:\strehl-scratch\impl\qh-review-shadow\logs'
foreach ($pl in 47, 30, 12) {
  $tag = "pp$pl-off"
  if (Test-Path "C:\strehl-scratch\impl\qh-review-shadow\render\$tag\sha256.txt") { "$tag done already"; continue }
  & python -I $R $tag $X "$AR\pp$pl" 'STREHL_OPTICAL_RESTORE=off' *> "$L\r-$tag.log"
  $rc = $LASTEXITCODE
  "$tag exit $rc $(Get-Content "$L\r-$tag.log" -Tail 1)"
  if ($rc -ne 0) { "stopping the batch"; break }
}
