# Lane qh-shadow, render batch 6: the product's planes 40 and 42 alone, and planes 40-42 as a three-plane stack (mean
# fold and default fold), to split the stack's fine-band loss between the engine's placement and resampling and the
# blending of neighbouring planes. Restoration off; c19.
$R = 'C:\strehl-scratch\impl\wt\qh-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts\render.py'
$X = 'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
$A = 'C:\strehl-scratch\impl\qh-shadow\arms'
$L = 'C:\strehl-scratch\impl\qh-shadow\logs'
$mean = @('ARG=--pyramid-exponent', 'ARG=1e-6', 'ARG=--pyramid-sharpen', 'ARG=1')
$jobs = @(
  @('pp40-off', 'pp40', @()),
  @('pp42-off', 'pp42', @()),
  @('pq3-mean', 'pq3', $mean),
  @('pq3-def', 'pq3', @())
)
foreach ($j in $jobs) {
  $tag, $arm, $extra = $j
  if (Test-Path "C:\strehl-scratch\impl\qh-shadow\render\$tag\sha256.txt") { "$tag done already"; continue }
  $pa = @('-I', $R, $tag, $X, "$A\$arm", 'STREHL_OPTICAL_RESTORE=off') + $extra
  & python @pa *> "$L\r-$tag.log"
  "$tag exit $LASTEXITCODE $(Get-Content "$L\r-$tag.log" -Tail 1)"
  if ($LASTEXITCODE -eq 5 -or $LASTEXITCODE -eq 3) { "stopping the batch"; break }
}
