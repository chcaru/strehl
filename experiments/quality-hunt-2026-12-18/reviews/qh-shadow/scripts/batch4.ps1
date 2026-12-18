# Review of qh-shadow, render batch 4 (the contradiction's cause): the other reviewer's six-group arms with the
# ordinary alignment map forced (STREHL_ALIGN_TILES=ladder: a similarity per frame with scale and rotation) instead
# of today's in-focus map (degenerate at one focus position: one scale for every frame, rotation zero). Default fold,
# restoration off, c19. Groups 11-16 read from the lane's arm folder (hard links; read only).
$R = 'C:\strehl-scratch\impl\wt\qh-review-shadow\experiments\quality-hunt-2026-12-18\reviews\qh-shadow\scripts\render.py'
$X = 'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
$L = 'C:\strehl-scratch\impl\qh-review-shadow\logs'
$jobs = @(
  @('s0106-lad', 'C:\strehl-scratch\impl\qh-review-shadow\arms\s0106'),
  @('s1116-lad', 'C:\strehl-scratch\impl\qh-shadow\arms\p6b')
)
foreach ($j in $jobs) {
  $tag, $arm = $j
  if (Test-Path "C:\strehl-scratch\impl\qh-review-shadow\render\$tag\sha256.txt") { "$tag done already"; continue }
  & python -I $R $tag $X $arm 'STREHL_OPTICAL_RESTORE=off' 'STREHL_ALIGN_TILES=ladder' *> "$L\r-$tag.log"
  $rc = $LASTEXITCODE
  "$tag exit $rc $(Get-Content "$L\r-$tag.log" -Tail 1)"
  if ($rc -ne 0) { "stopping the batch"; break }
}
