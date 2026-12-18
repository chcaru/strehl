# Lane qh-shadow, render batch 2: the close-up product at default settings with this lane's build (the identity
# check against qh-compute's cu-def, and the linear-domain restoration arm, test 5) and with the F3 branch's build
# (colour focus off and on, test 4). One at a time under gpu.lock (render.py).
$R = 'C:\strehl-scratch\impl\wt\qh-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts\render.py'
$Q = 'C:\strehl-scratch\impl\qh-shadow\bins\strehl-qhs.exe'
$F = 'C:\strehl-scratch\impl\qh-shadow\bins\strehl-f3.exe'
$P = 'C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392'
$L = 'C:\strehl-scratch\impl\qh-shadow\logs'
$jobs = @(
  @('cu-root-qhs', $Q, @('READ_AHEAD_MB=2048')),
  @('cu-lin-qhs', $Q, @('READ_AHEAD_MB=2048', 'STREHL_RESTORE_DOMAIN=linear')),
  @('cu-f3-off', $F, @('READ_AHEAD_MB=2048')),
  @('cu-f3-on', $F, @('READ_AHEAD_MB=2048', 'STREHL_COLOUR_FOCUS=on'))
)
foreach ($j in $jobs) {
  $tag, $exe, $extra = $j
  if (Test-Path "C:\strehl-scratch\impl\qh-shadow\render\$tag\sha256.txt") { "$tag done already"; continue }
  $pa = @('-I', $R, $tag, $exe, $P) + $extra
  & python @pa *> "$L\r-$tag.log"
  "$tag exit $LASTEXITCODE $(Get-Content "$L\r-$tag.log" -Tail 1)"
  if ($LASTEXITCODE -eq 5 -or $LASTEXITCODE -eq 3) { "stopping the batch"; break }
}
