# Review of qh-shadow, render batch 2: the every-2nd subset with its own alignment, restoration off, in-focus map
# (today's choice) and the ordinary map forced, to compare with qh-capture's pinned n11-p34e-nr / n11-p34o-nr.
$R = 'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\reviews\qh-shadow\scripts\render.py'
$X = 'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
$A = 'C:\strehl-scratch\impl\qh-review-shadow\arms'
$L = 'C:\strehl-scratch\impl\qh-review-shadow\logs'
$jobs = @(
  @('e2-infocus-nr', 'every2', @('READ_AHEAD_MB=2048', 'STREHL_OPTICAL_RESTORE=off')),
  @('e2-ladder-nr', 'every2', @('READ_AHEAD_MB=2048', 'STREHL_OPTICAL_RESTORE=off', 'STREHL_ALIGN_TILES=ladder'))
)
foreach ($j in $jobs) {
  $tag, $arm, $extra = $j
  if (Test-Path "C:\strehl-scratch\impl\qh-review-shadow\render\$tag\sha256.txt") { "$tag done already"; continue }
  $pa = @('-I', $R, $tag, $X, "$A\$arm") + $extra
  & python @pa *> "$L\r-$tag.log"
  $rc = $LASTEXITCODE
  "$tag exit $rc $(Get-Content "$L\r-$tag.log" -Tail 1)"
  if ($rc -ne 0) { "stopping the batch"; break }
}
