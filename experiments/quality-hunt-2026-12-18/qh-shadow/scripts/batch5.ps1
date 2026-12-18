# Lane qh-shadow, render batch 5 (the review's finding, its cause): the product's base groups with the Lanczos-3
# resampler and with hard-max selection, the late 6-group mean with Lanczos-3, and the two groups that fell back to
# one shot, alone. Restoration off; c19.
$R = 'C:\strehl-scratch\impl\wt\qh-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts\render.py'
$X = 'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
$A = 'C:\strehl-scratch\impl\qh-shadow\arms'
$L = 'C:\strehl-scratch\impl\qh-shadow\logs'
$mean = @('ARG=--pyramid-exponent', 'ARG=1e-6', 'ARG=--pyramid-sharpen', 'ARG=1')
$jobs = @(
  @('g9-off', 'g9', @()),
  @('g10-off', 'g10', @()),
  @('p6b-l3-mean', 'p6b', $mean + @('ARG=--resampler', 'ARG=lanczos3')),
  @('pf-hm', 'pf', @('READ_AHEAD_MB=2048', 'ARG=--pyramid-select', 'ARG=hard-max')),
  @('pf-l3', 'pf', @('READ_AHEAD_MB=2048', 'ARG=--resampler', 'ARG=lanczos3'))
)
foreach ($j in $jobs) {
  $tag, $arm, $extra = $j
  if (Test-Path "C:\strehl-scratch\impl\qh-shadow\render\$tag\sha256.txt") { "$tag done already"; continue }
  $pa = @('-I', $R, $tag, $X, "$A\$arm", 'STREHL_OPTICAL_RESTORE=off') + $extra
  & python @pa *> "$L\r-$tag.log"
  "$tag exit $LASTEXITCODE $(Get-Content "$L\r-$tag.log" -Tail 1)"
  if ($LASTEXITCODE -eq 5 -or $LASTEXITCODE -eq 3) { "stopping the batch"; break }
}
