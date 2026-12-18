# Review of qh-shadow, render batch 1. One render at a time under gpu.lock (render.py), reference build c19.
# The repeat set: the other reviewer's own arms rebuilt (groups 1-6, 3-4, 13-14; default fold, restoration off; their
# hashes are known), and single groups 2, 3, 7 and 8 as independent references. Then the every-2nd subset of the
# close-up with its own alignment: the in-focus map (today; reproduces qh-capture's n11-every2b) and the ordinary map
# forced (STREHL_ALIGN_TILES=ladder), each at the owner's defaults, warp maps kept.
$R = 'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\reviews\qh-shadow\scripts\render.py'
$X = 'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
$A = 'C:\strehl-scratch\impl\qh-review-shadow\arms'
$L = 'C:\strehl-scratch\impl\qh-review-shadow\logs'
$jobs = @(
  @('s0106-def', 's0106', @('STREHL_OPTICAL_RESTORE=off')),
  @('p0304-def', 'p0304', @('STREHL_OPTICAL_RESTORE=off')),
  @('p1314-def', 'p1314', @('STREHL_OPTICAL_RESTORE=off')),
  @('g2-off', 'g2', @('STREHL_OPTICAL_RESTORE=off')),
  @('g3-off', 'g3', @('STREHL_OPTICAL_RESTORE=off')),
  @('g7-off', 'g7', @('STREHL_OPTICAL_RESTORE=off')),
  @('g8-off', 'g8', @('STREHL_OPTICAL_RESTORE=off')),
  @('e2-infocus', 'every2', @('READ_AHEAD_MB=2048')),
  @('e2-ladder', 'every2', @('READ_AHEAD_MB=2048', 'STREHL_ALIGN_TILES=ladder'))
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
