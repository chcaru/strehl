# Lane qh-shadow, render batch 1: the repeat set's arms and the product's base-only arms, restoration off.
# Each render takes and releases gpu.lock itself (render.py); one at a time. Mean fold: exponent 1e-6, no ramp.
$R = 'C:\strehl-scratch\impl\wt\qh-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts\render.py'
$X = 'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
$A = 'C:\strehl-scratch\impl\qh-shadow\arms'
$L = 'C:\strehl-scratch\impl\qh-shadow\logs'
$mean = @('ARG=--pyramid-exponent', 'ARG=1e-6', 'ARG=--pyramid-sharpen', 'ARG=1')
$jobs = @(
  @('t14-mean', 't14', $mean),
  @('p1a-mean', 'p1a', $mean),
  @('p1b-mean', 'p1b', $mean),
  @('p2a-mean', 'p2a', $mean),
  @('p2b-mean', 'p2b', $mean),
  @('p4a-mean', 'p4a', $mean),
  @('p4b-mean', 'p4b', $mean),
  @('p6a-mean', 'p6a', $mean),
  @('p6b-mean', 'p6b', $mean),
  @('p6a-def', 'p6a', @()),
  @('p6b-def', 'p6b', @()),
  @('pf-off', 'pf', @('READ_AHEAD_MB=2048')),
  @('ho-off', 'ho', @('READ_AHEAD_MB=2048')),
  @('he-off', 'he', @('READ_AHEAD_MB=2048'))
)
foreach ($j in $jobs) {
  $tag, $arm, $extra = $j
  if (Test-Path "C:\strehl-scratch\impl\qh-shadow\render\$tag\sha256.txt") { "$tag done already"; continue }
  $pa = @('-I', $R, $tag, $X, "$A\$arm", 'STREHL_OPTICAL_RESTORE=off') + $extra
  & python @pa *> "$L\r-$tag.log"
  "$tag exit $LASTEXITCODE $(Get-Content "$L\r-$tag.log" -Tail 1)"
  if ($LASTEXITCODE -eq 5 -or $LASTEXITCODE -eq 3) { "stopping the batch"; break }
}
