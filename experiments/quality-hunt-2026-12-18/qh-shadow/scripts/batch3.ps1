# Lane qh-shadow, render batch 3 (test 2): the swap experiment. The product's base groups (pf) and its odd half (ho)
# with the plane at 60 680 swapped for repeat-set group 2 (pfs, hos), and that plane's own group alone (pp41).
# Restoration off, defaults otherwise, c19.
$R = 'C:\strehl-scratch\impl\wt\qh-shadow\experiments\quality-hunt-2026-12-18\qh-shadow\scripts\render.py'
$X = 'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
$A = 'C:\strehl-scratch\impl\qh-shadow\arms'
$L = 'C:\strehl-scratch\impl\qh-shadow\logs'
$jobs = @(
  @('pp41-off', 'pp41', @()),
  @('pfs-off', 'pfs', @('READ_AHEAD_MB=2048')),
  @('hos-off', 'hos', @('READ_AHEAD_MB=2048'))
)
foreach ($j in $jobs) {
  $tag, $arm, $extra = $j
  if (Test-Path "C:\strehl-scratch\impl\qh-shadow\render\$tag\sha256.txt") { "$tag done already"; continue }
  $pa = @('-I', $R, $tag, $X, "$A\$arm", 'STREHL_OPTICAL_RESTORE=off') + $extra
  & python @pa *> "$L\r-$tag.log"
  "$tag exit $LASTEXITCODE $(Get-Content "$L\r-$tag.log" -Tail 1)"
  if ($LASTEXITCODE -eq 5 -or $LASTEXITCODE -eq 3) { "stopping the batch"; break }
}
# test 3: single planes where the near dark surface (about plane 49) and the deeper bright one (about plane 16) are sharp
foreach ($t in @('pp49', 'pp16')) {
  $tag = "$t-off"
  if (Test-Path "C:\strehl-scratch\impl\qh-shadow\render\$tag\sha256.txt") { "$tag done already"; continue }
  & python -I $R $tag $X "$A\$t" 'STREHL_OPTICAL_RESTORE=off' *> "$L\r-$tag.log"
  "$tag exit $LASTEXITCODE $(Get-Content "$L\r-$tag.log" -Tail 1)"
}
